"""League tiers: Byte -> Kilobyte -> ... -> Petabyte.

Within a tier, learners race on weekly XP (Monday 00:00 UTC to Monday). When a week ends:
- the top PROMOTE learners of each tier move up a tier (not past the top),
- the bottom DEMOTE move down, but only in a tier where at least DEMOTE_MIN_ACTIVE learners earned XP
  (a handful of learners never pushes anyone down),
- learners who earned no XP that week stay where they are.

There is no scheduled job (the free API host sleeps): the first request that looks at leagues in a new week
settles every week that ended since the last settled one. Inserting the LeagueWeek row first, inside the
same transaction, means only one request can settle a given week.
"""
from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models import LeagueResult, LeagueWeek, User, XpEvent
from . import gamification, social

TIERS = ["Byte", "Kilobyte", "Megabyte", "Gigabyte", "Terabyte", "Petabyte"]
TOP = len(TIERS) - 1
PROMOTE = 5
DEMOTE = 5
DEMOTE_MIN_ACTIVE = 15
MAX_CATCH_UP_WEEKS = 8  # after a long quiet spell, settle at most this many missed weeks


def _week_xp(db: Session, start: datetime) -> dict[int, int]:
    """XP per active learner in the week that starts at `start`."""
    rows = db.execute(
        select(XpEvent.user_id, func.sum(XpEvent.amount))
        .join(User, User.id == XpEvent.user_id)
        .where(XpEvent.created_at >= start, XpEvent.created_at < start + timedelta(days=7), User.is_active.is_(True))
        .group_by(XpEvent.user_id)
    ).all()
    return {uid: int(xp) for uid, xp in rows if xp and xp > 0}


def _ranked(users: list[User], xp: dict[int, int]) -> list[User]:
    return sorted(users, key=lambda u: (-xp.get(u.id, 0), u.id))


def _settle(db: Session, start: datetime) -> None:
    xp = _week_xp(db, start)
    if not xp:
        return
    users = list(db.scalars(select(User).where(User.id.in_(xp.keys()))))
    by_tier: dict[int, list[User]] = {}
    for u in users:
        by_tier.setdefault(min(max(u.league_tier or 0, 0), TOP), []).append(u)
    for tier, members in by_tier.items():
        ranked = _ranked(members, xp)
        n = len(ranked)
        demote_from = n - DEMOTE if (tier > 0 and n >= DEMOTE_MIN_ACTIVE) else n
        for i, u in enumerate(ranked):
            new_tier = tier
            if i < PROMOTE and tier < TOP:
                new_tier = tier + 1
            elif i >= demote_from:
                new_tier = tier - 1
            db.add(LeagueResult(user_id=u.id, week=start.date(), tier=tier, new_tier=new_tier, rank=i + 1, xp=xp[u.id]))
            u.league_tier = new_tier


def settle_due(db: Session) -> int:
    """Settle every finished week that isn't settled yet. Returns how many weeks were settled."""
    current = social.week_start()
    last_settled = db.scalar(select(func.max(LeagueWeek.week)))
    if last_settled is None:
        weeks = [current - timedelta(days=7)]  # first run: just the week that has ended
    else:
        first = datetime.combine(last_settled, datetime.min.time(), tzinfo=current.tzinfo) + timedelta(days=7)
        weeks = []
        while first < current and len(weeks) < MAX_CATCH_UP_WEEKS:
            weeks.append(first)
            first += timedelta(days=7)
        if first < current:  # a very long quiet spell: skip ahead rather than settle months of weeks
            weeks = [current - timedelta(days=7 * (MAX_CATCH_UP_WEEKS - i)) for i in range(MAX_CATCH_UP_WEEKS)]
    settled = 0
    for start in weeks:
        try:
            with db.begin_nested():
                db.add(LeagueWeek(week=start.date()))
                db.flush()
                _settle(db, start)
            settled += 1
        except IntegrityError:
            continue  # another request settled this week first
    return settled


def tier_info(index: int) -> dict:
    index = min(max(index or 0, 0), TOP)
    return {"index": index, "name": TIERS[index], "next": TIERS[index + 1] if index < TOP else None, "prev": TIERS[index - 1] if index else None}


def board(db: Session, user: User) -> dict:
    """This week's race in the learner's tier: everyone in it who has XP this week, plus the learner."""
    debug = gamification.debug_active(user)
    # debug mode: shown in the top tier with the whole ladder unlocked (league_tier itself is not changed,
    # so the admin never appears in anyone else's Petabyte race)
    tier = TOP if debug else min(max(user.league_tier or 0, 0), TOP)
    start = social.week_start()
    xp = _week_xp(db, start)
    members = list(db.scalars(select(User).where(User.league_tier == tier, User.id.in_(set(xp) | {user.id}), User.is_active.is_(True))))
    ranked = _ranked(members, xp)
    if user not in ranked:  # (only if their account is inactive - show them anyway)
        ranked.append(user)
    if len(ranked) > 50:  # the top 49, and always the learner themselves
        ranked = ranked[:50] if user in ranked[:50] else ranked[:49] + [user]
    active = sum(1 for u in members if xp.get(u.id, 0) > 0)
    demotes = tier > 0 and active >= DEMOTE_MIN_ACTIVE
    following = social.following_ids(db, user)
    entries = []
    for i, u in enumerate(ranked):
        social.ensure_code(db, u)
        u_xp = xp.get(u.id, 0)
        zone = None
        if u_xp > 0 and i < PROMOTE and tier < TOP:
            zone = "up"
        elif demotes and u_xp > 0 and i >= active - DEMOTE:
            zone = "down"
        entries.append({
            "rank": i + 1, "name": u.name, "avatar_url": u.avatar_url, "code": u.friend_code, "xp": u_xp,
            "streak": gamification.current_streak(u), "me": u.id == user.id, "following": u.id in following, "zone": zone,
        })
    return {
        "tier": tier_info(tier),
        "tiers": TIERS,
        "promote": PROMOTE if tier < TOP else 0,
        "demote": DEMOTE if demotes else 0,
        "entries": entries,
        "last_result": None if debug else last_result(db, user),
        "debug": debug,
    }


def last_result(db: Session, user: User) -> dict | None:
    """How the learner's most recently settled week ended, if it was last week."""
    last_week: date = (social.week_start() - timedelta(days=7)).date()
    r = db.scalar(select(LeagueResult).where(LeagueResult.user_id == user.id, LeagueResult.week == last_week))
    if r is None:
        return None
    outcome = "up" if r.new_tier > r.tier else "down" if r.new_tier < r.tier else "stay"
    return {"week": r.week.isoformat(), "outcome": outcome, "rank": r.rank, "xp": r.xp, "from": TIERS[r.tier], "to": TIERS[r.new_tier]}
