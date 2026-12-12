import json
from types import SimpleNamespace

import pytest

from app import ai

CTX = {"grammar_sva_001": "Quick rule: Ngôi thứ ba số ít dùng has.\nForm: He has a car."}
SENT = "He have a car."


def good():
    return {
        "verdict": "error",
        "target_used": True,
        "confidence": "high",
        "source_ids": ["grammar_sva_001"],
        "alternatives_ok": [],
        "praise_vi": "",
        "naturalness": {"level": "ok", "comment_vi": "Câu rõ nghĩa.", "better": "He has a car.",
                        "tips_vi": ["Dùng 'has' với he/she/it."]},
        "issues": [
            {
                "span": "He have",
                "tag": "SVA",
                "severity": "S2",
                "certainty": "error",
                "correction": "He has",
                "explanation_vi": "Chủ ngữ ngôi thứ ba số ít dùng 'has'.",
                "rule_id": "grammar_sva_001",
                "evidence_quote": "Ngôi thứ ba số ít dùng has.",
            }
        ],
    }


def test_valid_output_passes():
    assert ai.validate_evaluation(good(), SENT, CTX) == []


@pytest.mark.parametrize(
    "mutate,needle",
    [
        (lambda o: o["issues"][0].update(rule_id="grammar_fake_999"), "rule_id not in context"),
        (lambda o: o["issues"][0].update(evidence_quote="Quy tắc bịa ra."), "evidence_quote"),
        (lambda o: o.update(source_ids=["made_up"]), "source_ids"),
        (lambda o: o["issues"][0].update(tag="GRAMMAR"), "tag not in enum"),
        (lambda o: o["issues"][0].update(span="She have"), "span not found"),
        (lambda o: o["issues"][0].update(correction="He have"), "correction must differ"),
        (lambda o: o.update(verdict="correct"), "verdict correct requires empty issues"),
        (lambda o: o["issues"][0].update(explanation_vi="Third person uses has."), "Vietnamese"),
        (lambda o: o["issues"][0].update(rule_id=None, evidence_quote=None), "needs rule_id"),
        (lambda o: o.pop("naturalness"), "naturalness must be an object"),
        (lambda o: o["naturalness"].update(level="great"), "naturalness level"),
        (lambda o: o["naturalness"].update(tips_vi=[]), "needs a tip"),
        (lambda o: o["naturalness"].update(tips_vi=["Use has."]), "tips_vi"),
    ],
)
def test_fabrications_rejected(mutate, needle):
    o = good()
    mutate(o)
    assert any(needle in p for p in ai.validate_evaluation(o, SENT, CTX))


def test_ungrounded_issue_allowed_only_as_suggestion():
    o = good()
    o["issues"][0].update(rule_id=None, evidence_quote=None, certainty="unnatural")
    assert ai.validate_evaluation(o, SENT, CTX) == []


def test_capital_i_and_final_stop_count_as_corrections():
    o = good()
    o["issues"][0].update(span="he", correction="He")
    assert ai.validate_evaluation(o, "he has a car", CTX) == []


def test_repair_keeps_the_reply_but_never_keeps_an_unbacked_error():
    o = good()
    o["issues"][0].update(evidence_quote="Quy tắc bịa ra.")
    o["issues"].append({**o["issues"][0], "correction": "He have"})  # changes nothing
    ai.repair_issues(o, CTX)
    assert len(o["issues"]) == 1 and o["verdict"] == "needs_context"
    assert (o["issues"][0]["certainty"], o["issues"][0]["rule_id"]) == ("needs_context", None)
    assert ai.validate_evaluation(o, SENT, CTX) == []
    assert ai.repair_issues(good(), CTX) == good()  # a grounded error is untouched


def test_scrub_pii():
    assert ai.scrub_pii("mail me at a.b@x.com or 0912 345 678") == "mail me at [email] or [phone]"


class FakeCompletions:
    def __init__(self, contents):
        self.contents = list(contents)
        self.calls = 0

    def create(self, **kw):
        self.calls += 1
        c = self.contents.pop(0)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=c))],
            usage=SimpleNamespace(prompt_tokens=100, completion_tokens=50),
        )


def _client(db, contents):
    c = ai.LLMClient(db)
    fake = FakeCompletions(contents)
    c.providers = [{"kind": "api", "client": SimpleNamespace(chat=SimpleNamespace(completions=fake)), "model": "m"}]
    return c, fake


def test_empty_content_retried_then_degrades(db):
    c, fake = _client(db, ["   ", "", "\n"])
    with pytest.raises(ai.AIUnavailable):
        c.complete("t", "s", "u", lambda o: [])
    assert fake.calls == 3  # first try + 2 retries


def test_retry_recovers(db):
    c, fake = _client(db, ["not json", json.dumps({"ok": 1})])
    assert c.complete("t", "s", "u", lambda o: []) == {"ok": 1}


def test_groq_down_falls_through_to_chatgpt(db, monkeypatch):
    class Down:
        def create(self, **kw):
            raise ConnectionError("rate limited")

    c = ai.LLMClient(db)
    c.providers = [
        {"kind": "api", "client": SimpleNamespace(chat=SimpleNamespace(completions=Down())), "model": "g"},
        {"kind": "chatgpt", "model": "chatgpt:gpt-6-luna", "chatgpt_model": "gpt-6-luna"},
    ]
    replies = iter(["Sorry, I encountered an error.", 'Here:\n```json\n{"ok": 1}\n```'])
    monkeypatch.setattr(ai.chatgpt_web, "generate", lambda *a: next(replies))
    assert c.complete("t", "s", "u", lambda o: []) == {"ok": 1}


def test_chatgpt_parse_json():
    from app.chatgpt_web import parse_json

    assert parse_json('Đây:\n```json\n{"a": [1, {"b": "}"}]}\n```') == {"a": [1, {"b": "}"}]}
    assert parse_json('{"items": [{"x": 1}\n {"x": 2},]}') == {"items": [{"x": 1}, {"x": 2}]}


def test_chatgpt_leads_once_logged_in_then_groq_then_gemini_api(db, monkeypatch):
    from datetime import UTC, datetime

    from app.models import ChatGPTAuth

    monkeypatch.setattr(ai.settings, "groq_api_key", "g")
    monkeypatch.setattr(ai.settings, "gemini_api_key", "k")
    monkeypatch.setattr(ai.settings, "chatgpt_models", "gpt-6-luna")
    monkeypatch.setattr(ai.settings, "gemini_api_models", "api-model")
    assert not any(p["kind"] == "chatgpt" for p in ai.LLMClient(db).providers)  # not logged in: skipped
    db.add(ChatGPTAuth(id=1, access_token="a", account_id="acc", expires_at=datetime.now(UTC)))
    db.commit()
    models = [p["model"] for p in ai.LLMClient(db).providers]
    assert models[0] == "chatgpt:gpt-6-luna"
    assert models.index("api-model") > models.index("openai/gpt-oss-20b")


def test_gold_set_is_well_formed():
    from collections import Counter

    from test_gold_set import load_items

    from app.config import settings
    from app.taxonomy import ERROR_TAGS

    items = load_items()
    assert Counter(i["label"] for i in items) == {"correct": 40, "error": 40, "ambiguous": 20}
    assert len({i["sentence"] for i in items}) == len(items)
    points = "".join(p.read_text(encoding="utf-8") for p in (settings.content_dir / "grammar").glob("*.md"))
    for i in items:
        assert f"id: {i['target']}\n" in points, i["target"]
        assert set(i.get("expected_tags", [])) <= set(ERROR_TAGS)
        assert (i["label"] == "error") == bool(i.get("expected_tags")), i["sentence"]


def test_example_level_moves_half_a_band_per_window_of_sentences():
    from app.learning import band_from

    assert band_from([True] * 19) == 5.0  # not enough evidence yet
    assert band_from([True] * 40) == 6.0
    assert band_from([True] * 20 + [False] * 20) == 5.0
    assert band_from([True] * 20 + [True, False] * 10) == 5.5  # between the two thresholds: stays
    assert band_from([False] * 40) == 5.0 and band_from([True] * 400) == 7.5
