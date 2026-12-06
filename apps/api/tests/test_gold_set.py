"""Gold-set regression (PRD 23.6). Calls the real providers (Groq, Gemini web), slow and uses quota:
    uv run pytest -m eval -s
Uses the development database (needs imported content) and the keys in .env."""

import pytest
import yaml

from app import ai
from app.config import settings
from app.db import SessionLocal
from app.models import GrammarPoint

pytestmark = pytest.mark.eval


def test_gold_set_thresholds():
    items = yaml.safe_load((settings.content_dir / "evals" / "gold_set.yaml").read_text(encoding="utf-8"))
    stats = {"fp": 0, "correct": 0, "hit": 0, "errors": 0, "tag_ok": 0, "amb_ok": 0, "amb": 0, "valid": 0}
    with SessionLocal() as db:
        for it in items:
            gp = db.get(GrammarPoint, it["target"])
            try:
                out = ai.evaluate_sentence(db, it["sentence"], "Gold set check", gp)
                stats["valid"] += 1
            except ai.AIUnavailable:
                continue
            certain = [i for i in out["issues"] if i["certainty"] == "error"]
            if it["label"] == "correct":
                stats["correct"] += 1
                stats["fp"] += bool(certain)
            elif it["label"] == "error":
                stats["errors"] += 1
                stats["hit"] += bool(certain)
                stats["tag_ok"] += bool(certain) and certain[0]["tag"] in it.get("expected_tags", [])
            else:
                stats["amb"] += 1
                stats["amb_ok"] += not certain
            print(it["sentence"], "->", out["verdict"], [(i["tag"], i["certainty"]) for i in out["issues"]])
    print(stats)
    assert stats["valid"] / len(items) >= 0.98
    assert stats["fp"] / max(1, stats["correct"]) <= 0.05
    assert stats["hit"] / max(1, stats["errors"]) >= 0.85
    assert stats["tag_ok"] / max(1, stats["errors"]) >= 0.80
    assert stats["amb_ok"] / max(1, stats["amb"]) >= 0.80
