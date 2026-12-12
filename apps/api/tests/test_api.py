from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from app import learning
from app.models import ReviewItem

SVA = "grammar_sva_001"


def test_requires_login(db):
    from app.main import app

    with TestClient(app) as c:
        assert c.get("/api/v1/grammar").status_code == 401


def test_register_and_login(client):
    from app.main import app

    with TestClient(app) as c:
        dup = c.post("/api/v1/auth/register", json={"email": "A@Test.dev ", "password": "another-pass"})
        assert dup.status_code == 409  # emails compare case-insensitively
        assert c.post("/api/v1/auth/register", json={"email": "b@test.dev", "password": "short"}).status_code == 422
        assert c.post("/api/v1/auth/register", json={"email": "no-at-sign", "password": "long-enough"}).status_code == 422
        assert c.post("/api/v1/auth/login", json={"email": "a@test.dev", "password": "wrong-pass"}).status_code == 401
        assert c.post("/api/v1/auth/login", json={"email": "nobody@test.dev", "password": "x"}).status_code == 401
        assert c.post("/api/v1/auth/login", json={"email": "a@test.dev", "password": "test-pass-123"}).status_code == 200
        assert c.get("/api/v1/me").json()["email"] == "a@test.dev"


def test_login_throttled_after_repeated_failures(client):
    from app.main import app

    with TestClient(app) as c:
        codes = [
            c.post("/api/v1/auth/login", json={"email": "a@test.dev", "password": "bad"}).status_code for _ in range(11)
        ]
        assert codes[:10] == [401] * 10 and codes[10] == 429


def test_registration_can_be_closed(client, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "registration_open", False)
    r = client.post("/api/v1/auth/register", json={"email": "c@test.dev", "password": "long-enough"})
    assert r.status_code == 403


def test_users_do_not_see_each_other(client):
    from app.main import app

    client.post(f"/api/v1/exercises/{SVA}:g1/attempts", json={"response": "take"})
    assert client.get("/api/v1/errors").json()["total"] == 1
    with TestClient(app) as other:
        assert other.post("/api/v1/auth/register", json={"email": "b@test.dev", "password": "pass-b-123"}).status_code == 201
        assert other.get("/api/v1/errors").json()["total"] == 0
        assert other.get("/api/v1/data/export").json()["attempts"] == []
        err_id = client.get("/api/v1/errors").json()["items"][0]["id"]
        assert other.post(f"/api/v1/errors/{err_id}/rewrite", json={"sentence": "x"}).status_code == 404
        assert other.get("/api/v1/admin/review-queue").status_code == 403  # only the first account reviews
    assert client.get("/api/v1/admin/review-queue").status_code == 200


def test_foreign_origin_rejected(client):
    r = client.post(
        "/api/v1/reports", json={"kind": "content_issue", "ref_id": SVA}, headers={"Origin": "https://evil.example"}
    )
    assert r.status_code == 403
    assert r.headers["content-type"].startswith("application/problem+json")


def test_lesson_has_sources_and_no_answer_keys(client):
    les = client.get(f"/api/v1/grammar/{SVA}").json()
    assert len(les["sources"]) >= 2
    assert all("answer" not in e and "key" not in e for e in les["practice"] + les["diagnostic"])


def test_answer_refused_before_attempt(client):
    ex = f"{SVA}:r1"
    assert client.get(f"/api/v1/exercises/{ex}/answer").status_code == 409
    r = client.post(f"/api/v1/exercises/{ex}/attempts", json={"response": "are"}).json()
    assert r["result"] == "incorrect"
    assert client.get(f"/api/v1/exercises/{ex}/answer").json()["answer"] == "is"


def test_wrong_gap_fill_goes_to_error_bank_and_review(client, db, user):
    r = client.post(f"/api/v1/exercises/{SVA}:g1/attempts", json={"response": "take", "context": "lab"}).json()
    assert r["result"] == "incorrect" and r["max_rating"] == 1
    errs = client.get("/api/v1/errors").json()["items"]
    assert errs[0]["tag"] == "SVA" and errs[0]["source_text"].startswith("Learning a foreign language take")
    q = client.get("/api/v1/review/queue").json()["items"]
    assert any(i["item_type"] == "error" for i in q)


def test_production_without_ai_is_unclear_not_wrong(client):
    r = client.post(f"/api/v1/exercises/{SVA}:p1/attempts", json={"response": "My friend go to school."}).json()
    assert r["result"] == "unclear" and r["suggested_rating"] is None
    assert client.get("/api/v1/errors").json()["total"] == 0


def test_queue_priority(client, db, user):
    """22.3: recurring error first, then overdue (production before recognition), then new."""
    client.post(f"/api/v1/grammar/{SVA}/complete")
    for resp in ["take", "lives", "is"]:  # three different wrong sentences, same tag => recurring
        ex = {"take": "g1", "lives": "g2", "is": "g3"}[resp]
        client.post(f"/api/v1/exercises/{SVA}:{ex}/attempts", json={"response": resp})
    past = datetime.now(UTC) - timedelta(days=3)
    for it in db.query(ReviewItem).filter(ReviewItem.item_type == "skill"):
        st = dict(it.fsrs_state)
        st["last_review"] = (past - timedelta(days=5)).isoformat()
        it.fsrs_state = st
        it.due_at = past
    db.commit()
    q = learning.build_queue(db, user.id)
    groups = [r["priority"] for r in q]
    assert groups == sorted(groups) and groups[0] == 0
    skills = [r["item"].facet for r in q if r["item"].item_type == "skill"]
    assert skills.index("production") < skills.index("recognition")


def test_rate_applies_fsrs_and_hint_cap(client):
    client.post(f"/api/v1/grammar/{SVA}/complete")
    item = next(i for i in client.get("/api/v1/review/queue").json()["items"] if i.get("facet") == "recognition")
    ex = item["exercise"]["id"]
    key = client.post(f"/api/v1/exercises/{ex}/attempts", json={"response": "x", "context": "review"})  # make answer visible
    ans = client.get(f"/api/v1/exercises/{ex}/answer").json()["answer"]
    att = client.post(
        f"/api/v1/exercises/{ex}/attempts", json={"response": ans, "hint_level": 2, "context": "review", "try_no": 2}
    ).json()
    assert key.status_code == 200 and att["max_rating"] == 2
    r = client.post(f"/api/v1/review/{item['id']}/rate", json={"rating": 4, "attempt_id": att["attempt_id"]}).json()
    assert r["rating"] == 2  # capped by hint level 2 => Hard


def test_rate_requires_attempt(client):
    client.post(f"/api/v1/grammar/{SVA}/complete")
    item = client.get("/api/v1/review/queue").json()["items"][0]
    assert client.post(f"/api/v1/review/{item['id']}/rate", json={"rating": 3}).status_code == 409


def test_export_import_roundtrip(client):
    client.post(f"/api/v1/grammar/{SVA}/complete")
    client.post(f"/api/v1/exercises/{SVA}:g1/attempts", json={"response": "take"})
    client.post(f"/api/v1/exercises/{SVA}:r1/attempts", json={"response": "is"})
    before = client.get("/api/v1/data/export").json()
    assert client.delete("/api/v1/data").status_code == 200
    assert client.get("/api/v1/data/export").json()["attempts"] == []
    r = client.post("/api/v1/data/import", json=before)
    assert r.status_code == 200, r.text
    after = client.get("/api/v1/data/export").json()
    for k in ["attempts", "error_records", "review_items", "review_logs", "mastery", "benchmark_essays"]:
        strip = lambda rows: sorted(({x: v for x, v in r.items() if x != "updated_at"} for r in rows), key=str)  # noqa: E731
        assert strip(after[k]) == strip(before[k]), k


def test_csv_export(client):
    client.post(f"/api/v1/exercises/{SVA}:r1/attempts", json={"response": "is"})
    r = client.get("/api/v1/data/export.csv?table=attempts")
    assert r.status_code == 200 and "exercise_id" in r.text


def test_mastery_needs_data(client, db, user):
    mc = learning.mastery_components(db, user.id, SVA)
    assert mc["score"] is None and all(c["value"] is None for c in mc["components"].values())


def test_lesson_resumes_with_latest_lesson_answers(client):
    ex = f"{SVA}:g1"
    assert client.get(f"/api/v1/grammar/{SVA}").json()["last_attempts"] == {}
    client.post(f"/api/v1/exercises/{ex}/attempts", json={"response": "take", "context": "lesson"})
    client.post(f"/api/v1/exercises/{ex}/attempts", json={"response": "takes", "context": "lesson", "try_no": 2})
    client.post(f"/api/v1/exercises/{SVA}:r1/attempts", json={"response": "is", "context": "lab"})
    last = client.get(f"/api/v1/grammar/{SVA}").json()["last_attempts"]
    assert list(last) == [ex]  # lab attempts do not belong to the lesson
    assert last[ex]["response"] == "takes" and last[ex]["result"] == "correct" and last[ex]["max_rating"] == 4


def test_chat_answers_about_the_screen(client, monkeypatch):
    from app import ai, main

    seen = {}

    def fake(db, q, history, screen, gp, record, _band):
        seen.update(q=q, history=history, screen=screen, gp=gp and gp.id)
        return {"answer_vi": "Vì chủ ngữ là 'the number', số ít."}

    monkeypatch.setattr(main, "ai_on", lambda u: True)
    monkeypatch.setattr(ai, "chat_answer", fake)
    r = client.post(
        "/api/v1/chat",
        json={
            "question": "Sao dùng is?",
            "screen": "The number of cars is rising.",
            "grammar_id": SVA,
            "history": [{"role": "user", "content": "hi"}],
        },
    )
    assert r.status_code == 200 and r.json()["answer_vi"].startswith("Vì")
    assert seen == {
        "q": "Sao dùng is?",
        "history": [{"role": "user", "content": "hi"}],
        "screen": "The number of cars is rising.",
        "gp": SVA,
    }
    assert ai.validate_chat({"answer_vi": "Because it is singular."}) == ["answer_vi must be Vietnamese"]
    assert client.post("/api/v1/chat", json={"question": ""}).status_code == 422


def test_roadmap_lists_every_stage_with_planned_lessons(client):
    stages = client.get("/api/v1/grammar/roadmap").json()["stages"]
    items = [it for st in stages for it in st["items"]]
    assert len(stages) >= 3 and len({it["id"] for it in items}) == len(items)
    sva = next(it for it in items if it["id"] == SVA)
    assert sva["available"] and sva["state"] == "not_started" and sva["parts_done"] == 0
    les = client.get(f"/api/v1/grammar/{SVA}").json()
    for e in les["diagnostic"]:
        client.post(f"/api/v1/exercises/{e['id']}/attempts", json={"response": "x", "context": "lesson"})
    client.post(f"/api/v1/grammar/{SVA}/complete")
    stages = client.get("/api/v1/grammar/roadmap").json()["stages"]
    items = [it for st in stages for it in st["items"]]
    assert next(it for it in items if it["id"] == SVA)["parts_done"] == 2  # quick check + lesson read
    assert all((it["state"] == "planned") != it["available"] for it in items)  # still being written


def test_stage_test_mixes_earlier_stages_and_scores_first_tries(client, db, monkeypatch):
    from app import main
    from app.models import Exercise

    stages = client.get("/api/v1/grammar/roadmap").json()["stages"]
    assert stages[1]["test"] == {"unlocked": False, "best": None, "passed": False}
    assert client.post("/api/v1/grammar/stages/time/test").status_code == 409
    assert client.post("/api/v1/grammar/stages/nope/test").status_code == 404

    monkeypatch.setattr(
        main,
        "_lesson_parts_done",
        lambda db, uid, states: dict.fromkeys([it["id"] for st in stages for it in st["items"]], 4),
    )
    t = client.post("/api/v1/grammar/stages/time/test").json()
    assert len(t["items"]) == 20 and t["earlier"] == 8
    gps = {db.get(Exercise, x["id"]).grammar_point_id for x in t["items"]}
    stage1 = {it["id"] for it in stages[0]["items"]}
    assert gps & stage1 and gps - stage1  # earlier stage and this stage both appear
    assert all(x["type"] not in ("production", "concept") and "grammar_point" not in x for x in t["items"])

    first = t["items"][0]
    ans = db.get(Exercise, first["id"]).key["answer"]
    def post(r, n):
        body = {"response": r, "context": "stage_test", "try_no": n}
        return client.post(f"/api/v1/exercises/{first['id']}/attempts", json=body)
    assert post("zzz wrong", 1).status_code == 200
    assert post(str(ans), 2).status_code == 200  # a retry does not raise the score
    r = client.post(f"/api/v1/grammar/stage-tests/{t['test_id']}/finish").json()
    assert r["score"] == 0 and r["total"] == 20 and not r["passed"]
    assert sum(d["total"] for d in r["detail"]) == 20
    st = client.get("/api/v1/grammar/roadmap").json()["stages"][1]["test"]
    assert st["unlocked"] and st["best"] == {"score": 0, "total": 20}
