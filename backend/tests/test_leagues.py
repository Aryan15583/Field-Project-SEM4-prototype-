from datetime import timedelta

from sqlalchemy import func, select

from app.db import SessionLocal
from app.models import LeagueResult, LeagueWeek, User, XpEvent
from app.services import leagues, social

from .conftest import enroll


def _last_week_at(hours=1):
    return social.week_start() - timedelta(days=7) + timedelta(hours=hours)


def _learners(n, tier=0, xp=None, prefix="p"):
    """n learners in a tier; learner i earned xp[i] (default: n - i) XP last week."""
    ids = []
    with SessionLocal() as db:
        for i in range(n):
            u = User(email=f"{prefix}{i}@example.com", name=f"{prefix.upper()}{i}", league_tier=tier, mfa_enabled=True)
            db.add(u)
            db.flush()
            amount = (xp[i] if xp else n - i)
            if amount:
                db.add(XpEvent(user_id=u.id, amount=amount, reason="lesson", created_at=_last_week_at()))
            ids.append(u.id)
        db.commit()
    return ids


def _tiers(ids):
    with SessionLocal() as db:
        return [db.get(User, i).league_tier for i in ids]


def test_everyone_starts_in_byte_and_sees_their_tier(client):
    enroll(client)
    data = client.get("/api/leaderboard", params={"scope": "league"}).json()
    assert data["tier"] == {"index": 0, "name": "Byte", "next": "Kilobyte", "prev": None}
    assert data["tiers"][0] == "Byte" and data["tiers"][-1] == "Petabyte"
    assert [e["me"] for e in data["entries"]] == [True] and data["entries"][0]["xp"] == 0
    assert data["promote"] == 5 and data["demote"] == 0 and data["last_result"] is None


def test_top_five_move_up_and_a_week_is_settled_once(client):
    ids = _learners(8, tier=0)
    enroll(client)
    client.get("/api/leaderboard", params={"scope": "league"})  # first look this week settles last week
    assert _tiers(ids) == [1, 1, 1, 1, 1, 0, 0, 0]
    client.get("/api/leaderboard")  # any scope; already settled: nothing changes twice
    assert _tiers(ids) == [1, 1, 1, 1, 1, 0, 0, 0]
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(LeagueWeek)) == 1
        assert db.scalar(select(func.count()).select_from(LeagueResult)) == 8
        top = db.scalar(select(LeagueResult).where(LeagueResult.user_id == ids[0]))
        assert (top.rank, top.xp, top.tier, top.new_tier) == (1, 8, 0, 1)


def test_demotion_only_in_a_busy_tier_and_idle_learners_stay(client):
    busy = _learners(16, tier=2, prefix="b")
    quiet = _learners(6, tier=3, prefix="q")
    idle = _learners(2, tier=2, xp=[0, 0], prefix="i")
    enroll(client)
    client.get("/api/leaderboard", params={"scope": "league"})
    assert _tiers(busy) == [3] * 5 + [2] * 6 + [1] * 5
    assert _tiers(quiet) == [4] * 5 + [3]  # 6 active learners: nobody is pushed down
    assert _tiers(idle) == [2, 2]


def test_the_top_tier_has_nowhere_to_go_but_can_be_left(client):
    top = _learners(15, tier=leagues.TOP, prefix="t")
    enroll(client)
    client.get("/api/leaderboard", params={"scope": "league"})
    assert _tiers(top) == [leagues.TOP] * 10 + [leagues.TOP - 1] * 5


def test_last_result_and_zones_on_the_board(client):
    enroll(client)
    with SessionLocal() as db:
        me = db.scalar(select(User).where(User.email == "learner@example.com"))
        db.add(XpEvent(user_id=me.id, amount=50, reason="lesson", created_at=_last_week_at()))
        db.commit()
    data = client.get("/api/leaderboard", params={"scope": "league"}).json()
    assert data["last_result"] == {"week": _last_week_at().date().isoformat(), "outcome": "up", "rank": 1, "xp": 50, "from": "Byte", "to": "Kilobyte"}
    assert data["tier"]["name"] == "Kilobyte"
    # this week: three rivals in Kilobyte, I lead with real XP -> in the promotion zone
    rivals = _learners(3, tier=1, prefix="r")
    with SessionLocal() as db:
        for i, uid in enumerate(rivals):
            db.add(XpEvent(user_id=uid, amount=10 + i, reason="lesson"))
        db.add(XpEvent(user_id=me.id, amount=40, reason="lesson"))
        db.commit()
    board = client.get("/api/leaderboard", params={"scope": "league"}).json()["entries"]
    assert board[0]["me"] and board[0]["xp"] == 40 and board[0]["zone"] == "up"
    assert len(board) == 4 and all("@" not in str(e) for e in board)  # names only, never emails


def test_league_results_are_exported_and_deleted_with_the_account(client):
    enroll(client)
    with SessionLocal() as db:
        me = db.scalar(select(User).where(User.email == "learner@example.com"))
        db.add(XpEvent(user_id=me.id, amount=5, reason="lesson", created_at=_last_week_at()))
        db.commit()
        uid = me.id
    client.get("/api/leaderboard", params={"scope": "league"})
    export = client.get("/api/account/export").json()
    assert export["progress"]["league_tier"] == 1 and export["league_results"][0]["new_tier"] == 1
    with SessionLocal() as db:
        db.delete(db.get(User, uid))
        db.commit()
        assert db.scalar(select(LeagueResult.id).where(LeagueResult.user_id == uid)) is None
