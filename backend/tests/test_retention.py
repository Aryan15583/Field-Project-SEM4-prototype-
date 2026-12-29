"""Weekly recap, mistakes-only practice, the cost of the "nearly the answer" hint, and the admin insight pages."""
from datetime import timedelta

from app.db import SessionLocal
from app.models import Exercise, LessonAttempt

from .conftest import enroll
from .test_checkpoints import _path, _play_lesson
from .test_learning import _answer_for
from .test_practice import _first_lesson_with_mistake


def test_me_says_whether_the_streak_is_safe_today(client):
    enroll(client)
    assert client.get("/api/auth/me").json()["practiced_today"] is False
    _play_lesson(client, _path(client)["units"][0]["lessons"][0]["id"])
    assert client.get("/api/auth/me").json()["practiced_today"] is True


def test_weekly_recap(client):
    enroll(client)
    empty = client.get("/api/recap").json()
    assert empty["xp"] == 0 and empty["lessons"] == 0 and empty["accuracy"] is None and empty["best_day"] is None
    assert empty["league"] == "Byte"

    _first_lesson_with_mistake(client)  # one wrong answer, then all right
    r = client.get("/api/recap").json()
    assert r["xp"] > 0 and r["lessons"] == 1 and r["active_days"] == 1
    assert r["best_day"]["xp"] == r["xp"]
    assert 0 < r["accuracy"] < 100
    assert r["streak"] == 1 and r["xp_last_week"] == 0


def test_mistakes_practice_only_uses_questions_you_got_wrong(client):
    enroll(client)
    assert client.post("/api/practice/start", json={"mode": "mistakes"}).status_code == 409
    missed, _ = _first_lesson_with_mistake(client)
    assert client.get("/api/practice/summary").json()["missed_ever"] == 1
    t = client.post("/api/practice/start", json={"mode": "mistakes"})
    assert t.status_code == 200, t.text
    t = t.json()
    assert [q["id"] for q in t["questions"]] == [missed]
    assert t["mode"] == "mistakes" and "istakes" in t["title"]
    # the normal mix still draws on everything you have met
    assert len(client.post("/api/practice/start", json={}).json()["questions"]) > 1


def _play_with_hint(client, level):
    lesson_id = _path(client)["units"][0]["lessons"][0]["id"]
    s = client.post(f"/api/lessons/{lesson_id}/start").json()
    first = s["exercises"][0]["id"]
    h = client.post("/api/ai/hint", json={"exercise_id": first, "level": level, "attempt_id": s["attempt_id"]}).json()
    with SessionLocal() as db:
        for e in s["exercises"]:
            client.post(f"/api/attempts/{s['attempt_id']}/answer", json={"exercise_id": e["id"], "answer": _answer_for(db.get(Exercise, e["id"]))})
        db.get(LessonAttempt, s["attempt_id"]).started_at -= timedelta(minutes=5)
        db.commit()
    return h, client.post(f"/api/attempts/{s['attempt_id']}/complete").json()


def test_small_hints_are_free(client):
    enroll(client)
    h, done = _play_with_hint(client, 1)
    assert h["cost"] == "" and done["perfect"] is True and done["hinted"] == 0


def test_nearly_the_answer_hint_costs_the_perfect_bonus(client):
    enroll(client)
    h, done = _play_with_hint(client, 3)
    assert h["cost"] == "perfect"
    assert done["perfect"] is False and done["hinted"] == 1


def test_hint_cost_ignores_other_learners_attempts(client):
    enroll(client, "a@example.com", "A")
    lesson_id = _path(client)["units"][0]["lessons"][0]["id"]
    s = client.post(f"/api/lessons/{lesson_id}/start").json()
    client.post("/api/auth/logout")
    enroll(client, "b@example.com", "B")
    h = client.post("/api/ai/hint", json={"exercise_id": s["exercises"][0]["id"], "level": 3, "attempt_id": s["attempt_id"]}).json()
    assert h["cost"] == ""
    with SessionLocal() as db:
        assert not db.get(LessonAttempt, s["attempt_id"]).hinted


def test_admin_lesson_stats_and_feedback_trends(client):
    enroll(client)
    _first_lesson_with_mistake(client)
    second = _path(client)["units"][0]["lessons"][1]["id"]
    assert client.post(f"/api/lessons/{second}/start").status_code == 200  # started, never finished
    client.post("/api/feedback", json={"category": "idea", "message": "More SQL lessons please!", "rating": 4, "page": "/learn?course=sql"})
    client.post("/api/feedback", json={"category": "bug", "message": "The run button froze once.", "rating": 2, "page": "/learn"})
    client.post("/api/feedback", json={"category": "other", "message": "Nice app, keep it going."})
    # learners can't see either
    assert client.get("/api/admin/stats/lessons?course=python").status_code == 404
    assert client.get("/api/admin/feedback/trends").status_code == 404
    client.post("/api/auth/logout")

    enroll(client, "admin@example.com", "Ada")
    s = client.get("/api/admin/stats/lessons?course=python").json()
    assert s["totals"] == {"starts": 2, "finishes": 1, "learners": 1}
    quit = next(x for x in s["lessons"] if x["lesson_id"] == second)
    assert quit["quit_rate"] == 100 and s["lessons"][0]["lesson_id"] == second
    assert len(s["missed"]) == 1 and s["missed"][0]["misses"] == 1
    assert client.get("/api/admin/stats/lessons?course=nope").status_code == 404

    t = client.get("/api/admin/feedback/trends").json()
    assert t["total"] == 3 and t["avg_rating"] == 3.0
    assert t["ratings"]["4"] == 1 and t["ratings"]["2"] == 1
    assert t["categories"] == {"bug": 1, "idea": 1, "content": 0, "other": 1}
    assert t["pages"][0] == {"page": "/learn", "count": 2, "avg_rating": 3.0}  # query strings are grouped together
    assert sum(w["count"] for w in t["per_week"]) == 3 and len(t["per_week"]) == 8


def test_offline_pack_has_only_lessons_you_finished_and_checks_like_the_server(client):
    from app.services import grading

    enroll(client)
    assert client.get("/api/practice/offline-pack").json()["questions"] == []
    missed, quick = _first_lesson_with_mistake(client)
    pack = client.get("/api/practice/offline-pack").json()
    qs = pack["questions"]
    first_lesson = _path(client)["units"][0]["lessons"][0]["id"]
    assert qs and all(q["kind"] in ("mcq", "fill", "order") for q in qs)
    assert qs[0]["id"] == missed and qs[0]["missed"] is True  # mistakes come first
    with SessionLocal() as db:
        for q in qs:
            ex = db.get(Exercise, q["id"])
            assert ex.lesson_id == first_lesson
            # the answer the device would accept is the one the server accepts
            c = q["check"]
            answer = c["token"] if ex.kind == "mcq" else c["accepted"][0] if ex.kind == "fill" else c["alternatives"][0]
            assert grading.grade(ex, answer), ex.id
            if ex.kind == "mcq":
                assert c["token"] in q["data"]["option_tokens"]
    assert client.get("/api/practice/offline-pack").status_code == 200
    client.post("/api/auth/logout")
    assert client.get("/api/practice/offline-pack").status_code == 401
