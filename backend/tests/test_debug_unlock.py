"""Admin debug mode shows everything unlocked (achievements, top league, quests, freezes, practice) without saving any of it."""
from sqlalchemy import func, select

from app.db import SessionLocal
from app.models import DailyQuest, ReviewItem, User, UserBadge
from app.services import gamification, leagues

from .conftest import enroll


def _counts(email):
    with SessionLocal() as db:
        uid = db.scalar(select(User.id).where(User.email == email))
        badges = db.scalar(select(func.count(UserBadge.id)).where(UserBadge.user_id == uid))
        reviews = db.scalar(select(func.count(ReviewItem.id)).where(ReviewItem.user_id == uid))
        quests = db.scalar(select(func.count(DailyQuest.id)).where(DailyQuest.user_id == uid))
        tier = db.get(User, uid).league_tier
    return badges, reviews, quests, tier


def test_debug_mode_unlocks_everything_and_saves_nothing(client):
    enroll(client, "admin@example.com", "Admin")
    before = _counts("admin@example.com")
    client.post("/api/admin/debug", json={"on": True})

    me = client.get("/api/auth/me").json()
    assert set(me["badges"]) == set(gamification.BADGES)
    assert me["streak_freezes"] == gamification.MAX_FREEZES
    stats = client.get("/api/stats").json()
    assert stats["badges"] and all(b["earned"] and b["earned_at"] for b in stats["badges"])

    league = client.get("/api/leaderboard", params={"scope": "league"}).json()
    assert league["debug"] is True and league["tier"]["name"] == leagues.TIERS[-1] and league["last_result"] is None

    q = client.get("/api/quests").json()
    assert len(q["quests"]) == 3 and all(x["done"] and x["progress"] == x["target"] for x in q["quests"])
    assert q["bonus_earned"] is True and q["streak_freezes"] == gamification.MAX_FREEZES

    # practice opens before a single lesson is done; answering saves no review progress
    start = client.post("/api/practice/start", json={"course": "python"})
    assert start.status_code == 200, start.text
    s = start.json()
    first = s["questions"][0]
    r = client.post(f"/api/practice/{s['attempt_id']}/answer", json={"exercise_id": first["id"], "answer": "zzz"})
    assert r.status_code == 200, r.text

    assert _counts("admin@example.com") == before  # no badges, review items, quests or league change written

    client.post("/api/admin/debug", json={"on": False})
    me = client.get("/api/auth/me").json()
    assert me["badges"] == [] and me["streak_freezes"] == 1
    assert client.get("/api/leaderboard", params={"scope": "league"}).json()["tier"]["name"] == "Byte"
    assert client.post("/api/practice/start", json={"course": "python"}).status_code == 409


def test_learners_get_no_debug_unlocks(client):
    enroll(client)
    me = client.get("/api/auth/me").json()
    assert me["badges"] == [] and me["debug"] is False
    assert client.get("/api/leaderboard", params={"scope": "league"}).json()["debug"] is False
    assert all(not x["done"] for x in client.get("/api/quests").json()["quests"])
