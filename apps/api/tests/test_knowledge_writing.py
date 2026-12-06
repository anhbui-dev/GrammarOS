"""MVP 2 (Knowledge Base) and MVP 3 (Writing Studio)."""

from fastapi.testclient import TestClient

from app import ai
from app.content_ops import topic_dod, topic_lint
from app.models import ErrorRecord, Mastery

K, W = "/api/v1/knowledge", "/api/v1/writing"
COLLOC = "tech_automation_productivity:automate_routine_tasks"
TEXT = (
    "Many people thinks that automation is harmful. I believe it brings more benefits than problems. "
    "Machines have taken over repetitive tasks in many factories, so workers can focus on complex work."
)


# ---------- Knowledge Base ----------


def test_topics_detail_and_search(client):
    t = client.get(f"{K}/topics").json()
    assert {"topic_education", "topic_technology"} <= {x["id"] for x in t["topics"]}
    topic = client.get(f"{K}/topics/topic_technology").json()
    c = topic["clusters"][0]
    assert c["claim"] and c["mechanism"] and c["collocations"][0]["id"] == COLLOC
    assert c["grammar"][0]["id"] == "grammar_sva_001"  # idea -> grammar link
    assert topic["prompts"]  # idea -> writing link
    assert client.get(f"{K}/topics/nope").status_code == 404

    hits = client.get(f"{K}/search", params={"q": "routine tasks"}).json()["items"]
    assert [h["id"] for h in hits] == ["tech_automation_productivity"]
    hits = client.get(f"{K}/search", params={"q": "học phí"}).json()["items"]  # Vietnamese meanings too
    assert "edu_university_cost" in [h["id"] for h in hits]
    by_fn = client.get(f"{K}/search", params={"function": "concession"}).json()["items"]
    assert by_fn and all(p["function"] == "concession" for h in by_fn for p in h["sentence_patterns"])
    by_type = client.get(f"{K}/search", params={"essay_type": "problem_solution"}).json()["items"]
    ids = [h["id"] for h in by_type]
    assert {"tech_screen_time_children", "tech_personal_data_privacy"} <= set(ids)
    assert "tech_automation_productivity" not in ids


def test_favorite_feeds_quiz_and_answer_needs_attempt(client):
    assert client.post(f"{K}/favorites", json={"ref_id": "nope:x"}).status_code == 404
    assert client.post(f"{K}/favorites", json={"ref_id": COLLOC}).status_code == 200
    assert client.post(f"{K}/favorites", json={"ref_id": "edu_rote_learning"}).status_code == 200
    favs = client.get(f"{K}/topics").json()
    assert {f["ref_id"] for f in favs["favorites"]} == {COLLOC, "edu_rote_learning"}
    assert favs["quiz_due"] == 2
    assert client.get("/api/v1/review/queue").json()["items"] == []  # quiz cards stay out of grammar review

    items = {i["kind"]: i for i in client.get(f"{K}/quiz").json()["items"]}
    col = items["collocation"]
    assert "___" in col["example_blank"] and "automate routine tasks" not in col["example_blank"]
    assert "phrase" not in col  # the answer is not sent before an attempt
    assert client.post(f"{K}/quiz/{col['id']}/answer", json={"response": " "}).status_code == 422

    wrong = client.post(f"{K}/quiz/{col['id']}/answer", json={"response": "automatic routine work"}).json()
    assert wrong["result"] == "incorrect" and wrong["card"]["phrase"] == "automate routine tasks"
    r = client.post(f"{K}/quiz/{col['id']}/rate", json={"rating": 4, "attempt_id": wrong["attempt_id"]}).json()
    assert r["rating"] == 1  # a wrong recall cannot be rated easy

    idea = items["idea"]
    a = client.post(f"{K}/quiz/{idea['id']}/answer", json={"response": "students only repeat facts"}).json()
    assert a["result"] == "unclear" and a["card"]["mechanism"]
    assert (
        client.post(f"{K}/quiz/{idea['id']}/rate", json={"rating": 3, "attempt_id": a["attempt_id"]}).json()["rating"] == 3
    )
    assert client.get(f"{K}/topics").json()["quiz_due"] < 2

    client.delete(f"{K}/favorites/{COLLOC}")
    assert COLLOC not in {f["ref_id"] for f in client.get(f"{K}/topics").json()["favorites"]}


def test_topic_content_checks():
    good = {
        "id": "t",
        "title": "T",
        "clusters": [{"id": "c", "claim": "x", "essay_types": ["opinion"], "sentence_patterns": [{"function": "contrast"}]}],
    }
    assert topic_lint(good) == []
    bad = {**good, "clusters": [{**good["clusters"][0], "essay_types": ["essay"]}, {"id": "c", "claim": "y"}]}
    assert len(topic_lint(bad)) == 2  # bad essay type, duplicate id
    dod = topic_dod(good, grammar_ids=set())
    assert any("5 cụm ý" in x for x in dod) and any("collocation" in x for x in dod)


# ---------- Writing Studio ----------


def _fake_grammar(text):
    span = "people thinks"
    return {
        "issues": [
            {
                "span": span,
                "tag": "SVA",
                "severity": "S2",
                "certainty": "error",
                "correction": "people think",
                "explanation_vi": "Chủ ngữ số nhiều nên động từ không thêm -s.",
                "rule_id": "grammar_sva_001",
                "evidence_quote": None,
            }
        ],
        "used_well": [{"rule_id": "grammar_pp_ps_001", "span": "Machines have taken over"}],
        "source_ids": ["grammar_sva_001"],
        "confidence": "high",
        "summary_vi": "Bài khá rõ.",
        "text": text,
    }


def test_writing_flow_hides_corrections_until_self_revision(client, db, user, monkeypatch):
    prompts = client.get(f"{W}/prompts").json()["items"]
    assert any(p["task"] == "task1" for p in prompts)
    assert all(p["id"] != "w1_letter_complaint" for p in prompts)  # academic by default, no GT letter
    d = client.post(f"{W}/drafts", json={"prompt_id": "w2_automation"}).json()
    did = d["id"]
    d = client.put(
        f"{W}/drafts/{did}",
        json={
            "analysis": {"topic": "automation", "instruction": "agree or disagree"},
            "ideas": ["costs fall"],
            "stance": "agree",
            "plan": [{"topic_sentence": "Automation helps."}],
            "text": TEXT,
        },
    ).json()
    assert d["words"] == len(TEXT.split()) and d["plan"][0]["topic_sentence"] == "Automation helps."

    assert client.post(f"{W}/drafts/{did}/check", json={"kind": "grammar"}).status_code == 409  # AI off in tests
    monkeypatch.setattr(ai, "enabled_for", lambda u: True)
    monkeypatch.setattr(ai, "check_writing_grammar", lambda db, text, task: _fake_grammar(text))
    d = client.post(f"{W}/drafts/{did}/check", json={"kind": "grammar"}).json()
    issue = d["feedback"]["grammar"]["issues"][0]
    assert issue["span"] == "people thinks" and "correction" not in issue
    assert client.post(f"{W}/drafts/{did}/reveal").status_code == 409  # must try to fix it first

    client.put(f"{W}/drafts/{did}", json={"text": TEXT.replace("people thinks", "people think")})
    d = client.post(f"{W}/drafts/{did}/reveal").json()
    assert d["feedback"]["grammar"]["issues"][0]["correction"] == "people think"

    rec = db.query(ErrorRecord).filter_by(user_id=user.id, source_type="writing").one()
    assert rec.tag == "SVA" and str(rec.writing_draft_id) == did
    assert rec.source_text == "Many people thinks that automation is harmful."
    assert client.get("/api/v1/errors").json()["total"] == 1  # lands in the Error Bank
    db.expire_all()
    assert db.get(Mastery, (user.id, "grammar_pp_ps_001")).writing_evidence_at is not None

    t = client.get(f"{W}/trends").json()
    assert t["items"][0]["errors"] == 1 and t["items"][0]["top_tags"][0]["tag"] == "SVA"
    assert t["recurring"] == []  # one draft only

    exported = client.get("/api/v1/data/export").json()
    assert len(exported["writing_drafts"]) == 1
    assert client.post("/api/v1/data/import", json=exported).status_code == 200
    assert client.get(f"{W}/drafts/{did}").status_code == 200


def test_writing_rubric_check(client, monkeypatch):
    did = client.post(f"{W}/drafts", json={"prompt_id": "w2_automation"}).json()["id"]
    client.put(f"{W}/drafts/{did}", json={"text": TEXT})
    monkeypatch.setattr(ai, "enabled_for", lambda u: True)

    def fail(*a, **k):
        raise ai.AIUnavailable("validation_failed")

    monkeypatch.setattr(ai, "rubric_feedback", fail)
    assert client.post(f"{W}/drafts/{did}/check", json={"kind": "rubric"}).status_code == 503
    assert client.get(f"{W}/drafts/{did}").json()["text"] == TEXT  # nothing lost


def test_brainstorm_help_is_questions_then_kb(client):
    did = client.post(f"{W}/drafts", json={"prompt_id": "w2_screen_time"}).json()["id"]
    d = client.post(f"{W}/drafts/{did}/brainstorm-hint").json()
    assert d["hint_level"] == 1 and len(d["hints"]["questions"]) == 3 and not d["hints"]["ai_generated"]
    assert d["kb_ideas"] == []
    d = client.post(f"{W}/drafts/{did}/brainstorm-hint").json()
    assert d["hint_level"] == 2 and {k["topic_id"] for k in d["kb_ideas"]} == {"topic_technology"}


def test_paragraph_builder_from_idea_and_privacy(client):
    d = client.post(f"{W}/drafts", json={"cluster_id": "edu_rote_learning"}).json()
    assert d["mode"] == "paragraph" and d["cluster"]["planning_frame"] and d["min_words"] == 80
    from app.main import app

    with TestClient(app) as other:
        other.post("/api/v1/auth/register", json={"email": "b@test.dev", "password": "pass-b-123"})
        assert other.get(f"{W}/drafts/{d['id']}").status_code == 404
        assert other.get(f"{W}/drafts").json()["items"] == []


# ---------- validators (23.4 chain for the new AI tasks) ----------


def test_validate_rubric_rejects_scores_and_invented_quotes():
    ctx = {"TR": "x", "CC": "x", "LR": "x", "GRA": "x"}
    ok = {
        "criteria": [
            {
                "id": k,
                "strengths_vi": "Ý rõ ràng.",
                "improve_vi": ["Thêm ví dụ cụ thể."],
                "evidence": ["Machines have taken over"],
            }
            for k in ctx
        ],
        "priority_vi": "Thêm ví dụ.",
    }
    assert ai.validate_rubric(ok, TEXT, ctx) == []
    banded = {**ok, "priority_vi": "Bài này khoảng band 6, cần thêm ví dụ."}
    assert "no band scores or numeric scores" in ai.validate_rubric(banded, TEXT, ctx)
    invented = {**ok, "criteria": [{**ok["criteria"][0], "evidence": ["robots are great"]}, *ok["criteria"][1:]]}
    assert any("copied exactly" in p for p in ai.validate_rubric(invented, TEXT, ctx))
    missing = {**ok, "criteria": ok["criteria"][:3]}
    assert any("exactly" in p for p in ai.validate_rubric(missing, TEXT, ctx))


def test_validate_writing_grammar():
    ctx = {"grammar_sva_001": "Quick rule: verbs agree", "grammar_pp_ps_001": "Form: have + past participle"}
    out = _fake_grammar(TEXT)
    out["issues"][0]["evidence_quote"] = "verbs agree"
    assert ai.validate_writing_grammar(out, TEXT, ctx) == []
    out["used_well"] = [{"rule_id": "grammar_sva_001", "span": "Many people thinks that"}]  # overlaps the error
    assert any("overlaps" in p for p in ai.validate_writing_grammar(out, TEXT, ctx))
    out["used_well"] = [{"rule_id": "made_up", "span": "Machines"}]
    assert any("rule_id" in p for p in ai.validate_writing_grammar(out, TEXT, ctx))


def test_validate_brainstorm():
    good = {
        "questions": [
            {"question_vi": "Ai bị ảnh hưởng?", "angle": "stakeholder"},
            {"question_vi": "Vì sao điều này xảy ra?", "angle": "cause"},
        ]
    }
    assert ai.validate_brainstorm(good) == []
    english = {"questions": [{"question_vi": "Automation saves money.", "angle": "effect"}] * 2}
    assert ai.validate_brainstorm(english)
    assert ai.validate_brainstorm({"questions": good["questions"][:1]})


def test_task1_visuals_reach_the_page_and_the_ai(client, monkeypatch):
    from app.content_ops import visual_lint

    items = {p["id"]: p for p in client.get(f"{W}/prompts").json()["items"]}
    assert {items[i]["visual"]["type"] for i in items if items[i]["task"] == "task1"} >= {
        "line",
        "bar",
        "pie",
        "table",
        "process",
    }
    d = client.post(f"{W}/drafts", json={"prompt_id": "w1_cinema_line"}).json()
    assert d["visual"]["series"][0]["values"][0] == 4.0
    client.put(f"{W}/drafts/{d['id']}", json={"text": TEXT})
    monkeypatch.setattr(ai, "enabled_for", lambda u: True)
    seen = {}

    def fake(db, text, task):
        seen["task"] = task
        return _fake_grammar(text)

    monkeypatch.setattr(ai, "check_writing_grammar", fake)
    client.post(f"{W}/drafts/{d['id']}/check", json={"kind": "grammar"})
    assert "Country A: 2000: 4.0" in seen["task"]  # AI sees the numbers the learner sees

    assert visual_lint({"type": "line", "categories": ["a", "b"], "series": [{"name": "x", "values": [1]}]})
    assert visual_lint({"type": "table", "columns": ["a", "b"], "rows": [["1"]]})
    assert visual_lint({"type": "radar"})


def test_method_guides_follow_the_task_and_kind(client):
    from app.content_ops import guide_lint

    ids = {g["id"] for g in client.get(f"{W}/guides").json()["items"]}
    assert {
        "task1",
        "task2",
        "letter",
        "line",
        "bar",
        "pie",
        "table",
        "process",
        "opinion",
        "discussion",
        "adv_disadv",
        "problem_solution",
        "two_part",
    } <= ids
    g = client.post(f"{W}/drafts", json={"prompt_id": "w1_cinema_line"}).json()["guide"]
    assert g["id"] == "line" and "Overview" in [s["part"] for s in g["structure"]]
    assert g["steps_vi"] and any("overtook" in p for x in g["language"] for p in x["phrases"])  # kind + general
    assert any("Overall" in p for x in g["language"] for p in x["phrases"])
    g = client.post(f"{W}/drafts", json={"prompt_id": "w2_automation"}).json()["guide"]
    assert (
        g["id"] == "opinion"
        and g["steps_vi"] == next(x for x in client.get(f"{W}/guides").json()["items"] if x["id"] == "task2")["steps_vi"]
    )
    d = client.post(f"{W}/drafts", json={"cluster_id": "edu_rote_learning"}).json()
    assert d["guide"]["id"] == "task2"  # paragraph builder uses the Task 2 method
    did = d["id"]
    assert (
        client.put(f"{W}/drafts/{did}", json={"plan": [{"notes": "Overview: all fell"}]}).json()["plan"][0]["notes"]
        == "Overview: all fell"
    )
    assert guide_lint({"id": "essay", "title_vi": "x", "summary_vi": "y", "structure": [{"part": "A"}]})
