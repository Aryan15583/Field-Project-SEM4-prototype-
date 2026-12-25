from datetime import timedelta

from sqlalchemy import select

from app.db import SessionLocal
from app.models import DailyQuest, Exercise, User
from app.services import gamification

from .conftest import enroll
from .test_learning import _answer_for, _backdate, _first_lesson


def _user(email="learner@example.com") -> int:
    with SessionLocal() as db:
        return db.scalar(select(User.id).where(User.email == email))


def _set(uid, **fields):
    with SessionLocal() as db:
        u = db.get(User, uid)
        for k, v in fields.items():
            setattr(u, k, v)
        db.commit()


def _award(uid, amount=10):
    with SessionLocal() as db:
        u = db.get(User, uid)
        gamification.award_xp(db, u, amount, "lesson")
        db.commit()
        return u.streak_current, u.streak_freezes


def _play_lesson(client, perfect=True):
    lesson = _first_lesson(client)[0]
    start = client.post(f"/api/lessons/{lesson['id']}/start").json()
    aid = start["attempt_id"]
    with SessionLocal() as db:
        for i, e in enumerate(start["exercises"]):
            ex = db.get(Exercise, e["id"])
            if not perfect and i == 0:
                client.post(f"/api/attempts/{aid}/answer", json={"exercise_id": ex.id, "answer": "definitely wrong zzz"})
            client.post(f"/api/attempts/{aid}/answer", json={"exercise_id": ex.id, "answer": _answer_for(ex)})
    _backdate(aid)
    return client.post(f"/api/attempts/{aid}/complete").json()


# ------------------------------------------------------------------ streak freeze
def test_new_learners_start_with_one_freeze(client):
    enroll(client)
    me = client.get("/api/auth/me").json()
    assert me["streak_freezes"] == 1 and me["freeze_used_today"] is False


def test_a_freeze_covers_one_missed_day(client):
    enroll(client)
    uid = _user()
    today = gamification.today()
    _set(uid, streak_current=5, streak_best=5, streak_freezes=1, last_active_date=today - timedelta(days=2))
    assert client.get("/api/auth/me").json()["streak"] == 5  # still alive: the freeze can cover yesterday
    assert _award(uid) == (6, 0)  # the freeze is spent and the streak carries on
    me = client.get("/api/auth/me").json()
    assert me["streak"] == 6 and me["freeze_used_today"] is True and me["streak_freezes"] == 0


def test_too_many_missed_days_reset_the_streak_and_keep_the_freeze(client):
    enroll(client)
    uid = _user()
    _set(uid, streak_current=9, streak_best=9, streak_freezes=1, last_active_date=gamification.today() - timedelta(days=3))
    assert client.get("/api/auth/me").json()["streak"] == 0  # two missed days, one freeze: it's gone
    assert _award(uid) == (1, 1)
    assert client.get("/api/auth/me").json()["streak_best"] == 9


def test_freezes_are_earned_every_7_days_up_to_two(client):
    enroll(client)
    uid = _user()
    yesterday = gamification.today() - timedelta(days=1)
    _set(uid, streak_current=6, streak_freezes=0, last_active_date=yesterday)
    assert _award(uid) == (7, 1)
    assert _award(uid) == (7, 1)  # same day: nothing more
    _set(uid, streak_current=13, streak_freezes=2, last_active_date=yesterday)
    assert _award(uid) == (14, 2)  # already at the maximum


# ------------------------------------------------------------------ daily quests
def test_three_quests_a_day_and_they_are_stable(client):
    enroll(client)
    first = client.get("/api/quests").json()
    assert len(first["quests"]) == 3 and first["quests"][0]["key"] == "xp"
    assert len({q["key"] for q in first["quests"]}) == 3
    assert all(q["progress"] == 0 and not q["done"] for q in first["quests"])
    assert client.get("/api/quests").json()["quests"] == first["quests"]
    assert first["streak_freezes"] == 1 and first["max_freezes"] == 2 and first["bonus_xp"] == 15


def test_quests_count_real_progress_and_pay_the_bonus_once(client):
    enroll(client)
    uid = _user()
    client.get("/api/quests")
    with SessionLocal() as db:  # pin today's quests so the test doesn't depend on the random pick
        rows = list(db.scalars(select(DailyQuest).where(DailyQuest.user_id == uid).order_by(DailyQuest.id)))
        for q, (key, target) in zip(rows, [("xp", 15), ("lessons", 1), ("perfect", 1)]):
            q.key, q.target = key, target
        db.commit()
    done = _play_lesson(client, perfect=True)
    assert done["xp_awarded"] == 15
    data = client.get("/api/quests").json()
    assert all(q["done"] for q in data["quests"]) and data["bonus_earned"] is True
    me = client.get("/api/auth/me").json()
    assert me["xp_total"] == 15 + 15  # lesson XP + the all-quests bonus
    # more XP the same day doesn't pay the bonus again
    _award(uid, 10)
    assert client.get("/api/auth/me").json()["xp_total"] == 40


def test_correct_answers_count_once_per_question(client):
    enroll(client)
    uid = _user()
    client.get("/api/quests")
    with SessionLocal() as db:
        q = db.scalars(select(DailyQuest).where(DailyQuest.user_id == uid).order_by(DailyQuest.id)).all()[1]
        q.key, q.target = "correct", 50
        db.commit()
    lesson = _first_lesson(client)[0]
    start = client.post(f"/api/lessons/{lesson['id']}/start").json()
    aid = start["attempt_id"]
    with SessionLocal() as db:
        ex = db.get(Exercise, start["exercises"][0]["id"])
    body = {"exercise_id": ex.id, "answer": _answer_for(ex)}
    client.post(f"/api/attempts/{aid}/answer", json=body)
    client.post(f"/api/attempts/{aid}/answer", json=body)  # the same right answer again
    correct = next(x for x in client.get("/api/quests").json()["quests"] if x["key"] == "correct")
    assert correct["progress"] == 1


def test_quests_need_sign_in_are_exported_and_deleted_with_the_account(client):
    assert client.get("/api/quests").status_code == 401
    enroll(client)
    client.get("/api/quests")
    export = client.get("/api/account/export").json()
    assert len(export["daily_quests"]) == 3 and export["progress"]["streak_freezes"] == 1
    uid = _user()
    with SessionLocal() as db:
        db.delete(db.get(User, uid))
        db.commit()
        assert db.scalar(select(DailyQuest.id).where(DailyQuest.user_id == uid)) is None
