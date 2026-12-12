from datetime import UTC, date, datetime, timedelta

from conftest import EMAIL, PASSWORD

from app import ai, main
from app.content_ops import import_content
from app.models import Attempt, ErrorRecord, Exercise

GP = "grammar_sva_001"


def _change(client, current, new):
    return client.post("/api/v1/auth/password", json={"current": current, "new": new})


def test_password_change_signs_out_other_sessions(client):
    old_cookie = client.cookies.get("grammaros_session")
    backup = client.get("/api/v1/data/export").json()
    assert _change(client, "wrong", "brand-new-pass").status_code == 422
    assert _change(client, PASSWORD, "short").status_code == 422
    assert _change(client, PASSWORD, "brand-new-pass").status_code == 200
    assert client.get("/api/v1/me").status_code == 200  # this device stays signed in
    new_cookie = client.cookies.get("grammaros_session")
    assert client.post("/api/v1/data/import", json=backup).status_code == 200
    client.cookies.clear()
    client.cookies.set("grammaros_session", old_cookie)
    assert client.get("/api/v1/me").status_code == 401  # even after restoring an older backup
    client.cookies.clear()
    client.cookies.set("grammaros_session", new_cookie)
    assert client.get("/api/v1/me").status_code == 200
    assert client.post("/api/v1/auth/login", json={"email": EMAIL, "password": PASSWORD}).status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": EMAIL, "password": "brand-new-pass"}).status_code == 200


def test_new_situation_once_authored_ones_are_used(client, db, user, monkeypatch):
    made = []

    def fake(_db, gp, existing, _band):
        made.append(len(existing))
        return {"prompt_vi": "Kể một việc bạn của bạn làm mỗi tối.", "model_answer": "My friend reads every night."}

    monkeypatch.setattr(ai, "make_production_prompt", fake)
    authored = db.query(Exercise).filter_by(grammar_point_id=GP, type="production", phase="practice").all()
    for e in authored[:-1]:
        db.add(Attempt(user_id=user.id, exercise_id=e.id, response="x", result="unclear", grading_tier="T3"))
    db.commit()
    main.top_up_production(user.id, GP)
    assert not made  # one authored situation is still unused
    db.add(Attempt(user_id=user.id, exercise_id=authored[-1].id, response="x", result="unclear", grading_tier="T3"))
    db.commit()
    main.top_up_production(user.id, GP)
    main.top_up_production(user.id, GP)  # the new one is unused: nothing more
    assert made == [len(authored)]
    gen = db.query(Exercise).filter_by(phase="generated").one()
    import_content(db)  # a deploy re-imports content: AI situations survive
    db.refresh(gen)
    assert gen.phase == "generated"

    client.post(f"/api/v1/exercises/{gen.id}/attempts", json={"response": "My friend reads."}).raise_for_status()
    backup = client.get("/api/v1/data/export").json()
    assert [e["id"] for e in backup["generated_exercises"]] == [gen.id]
    client.delete("/api/v1/data").raise_for_status()
    db.delete(gen)  # as on a different database
    db.commit()
    assert client.post("/api/v1/data/import", json=backup).status_code == 200
    assert db.get(Exercise, gen.id).phase == "generated"


def test_model_sentence_must_pass_the_checker(db, monkeypatch):
    from app.models import GrammarPoint

    made = {"prompt_vi": "Kể một việc bạn của bạn làm mỗi tối.", "model_answer": "My friend read every night."}
    monkeypatch.setattr(ai.LLMClient, "complete", lambda self, *a, **k: made)
    monkeypatch.setattr(ai, "evaluate_sentence", lambda *a: {"target_used": True, "issues": [{"certainty": "error"}]})
    try:
        ai.make_production_prompt(db, db.get(GrammarPoint, GP), [])
        raise AssertionError("a wrong model sentence was accepted")
    except ai.AIUnavailable:
        pass


def test_chat_gets_the_learners_own_record(client, db, user, monkeypatch):
    seen = {}
    monkeypatch.setattr(main, "ai_on", lambda u: True)
    fake = lambda self, task, system, text, *a, **k: seen.update(text=text) or {"answer_vi": "ừ"}  # noqa: E731
    monkeypatch.setattr(ai.LLMClient, "complete", fake)
    db.add(ErrorRecord(user_id=user.id, source_text="He have a car.", corrected_text="He has a car.", span="have", tag="SVA",
                       severity="S2", certainty="error", explanation="x"))
    db.commit()
    client.post("/api/v1/chat", json={"question": "mình đã làm bài test chưa"}).raise_for_status()
    record = seen["text"].split("<learner_record>")[1].split("</learner_record>")[0]
    assert "(1)" in record and "He have a car" not in record
    assert "Stage 1" in record and "Test: locked, not taken" in record
    assert "Review items due today: 0" in record and EMAIL not in record and "[phone]" not in record


def test_home_week_and_stickers_come_from_real_activity(client, db, user):
    h = client.get("/api/v1/home").json()
    assert h["stickers"] == [] and h["streak_days"] == 0 and h["week"] == [False] * 7 and h["days_to_exam"] is None
    ex = db.query(Exercise).filter_by(grammar_point_id=GP, type="mcq").first()
    now = datetime.now(UTC)
    for day in range(5):  # five days in a row, ten correct answers
        for _ in range(2):
            db.add(Attempt(user_id=user.id, exercise_id=ex.id, response="x", result="correct", grading_tier="T1",
                           created_at=now - timedelta(days=day)))
    db.commit()
    h = client.get("/api/v1/home").json()
    assert h["streak_days"] == 5 and h["week"][h["today_index"]]
    assert h["stickers"] == ["ten", "fire"]
    assert main._longest_streak({date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 9)}) == 2
