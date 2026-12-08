"""Gold-set regression (PRD 23.6). Calls the real providers, slow and uses quota:
    RUN_EVAL=1 uv run pytest -m eval -s tests/test_gold_set.py
Uses the test database and the keys in .env.
EVAL_CACHE=<file.json> keeps each answer, so a run stopped by a rate limit continues where it left off.
EVAL_PAUSE_S=<seconds> spaces the calls out (Groq's free tier allows about two checks a minute)."""

import json
import os
import time
from pathlib import Path

import pytest
import yaml
from sqlalchemy import select

from app import ai
from app.config import settings
from app.models import AiCallLog, GrammarPoint

pytestmark = pytest.mark.eval


def load_items() -> list[dict]:
    return yaml.safe_load((settings.content_dir / "evals" / "gold_set.yaml").read_text(encoding="utf-8"))


def test_gold_set_thresholds(db):
    items = load_items()
    cache_file = Path(os.environ["EVAL_CACHE"]) if os.environ.get("EVAL_CACHE") else None
    cache = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file and cache_file.exists() else {}
    for it in items:
        if it["sentence"] in cache:
            continue
        try:
            out = ai.evaluate_sentence(db, it["sentence"], "Gold set check", db.get(GrammarPoint, it["target"]))
        except ai.AIUnavailable:
            last = db.scalar(select(AiCallLog.validation_result).order_by(AiCallLog.created_at.desc()).limit(1))
            if str(last).startswith("invalid"):
                cache[it["sentence"]] = None  # the model could not produce a usable answer: that counts
            continue  # provider or quota failure: not a measurement
        out["model"] = db.scalar(select(AiCallLog.model).order_by(AiCallLog.created_at.desc()).limit(1))
        cache[it["sentence"]] = out
        if cache_file:
            cache_file.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
        time.sleep(float(os.environ.get("EVAL_PAUSE_S", "0")))

    stats = {"fp": 0, "correct": 0, "hit": 0, "errors": 0, "tag_ok": 0, "amb_ok": 0, "amb": 0, "valid": 0}
    models: dict[str, int] = {}
    for it in items:
        out = cache.get(it["sentence"])
        if out is None:
            continue
        stats["valid"] += 1
        models[out["model"]] = models.get(out["model"], 0) + 1
        certain = [i for i in out["issues"] if i["certainty"] == "error"]
        if it["label"] == "correct":
            stats["correct"] += 1
            stats["fp"] += bool(certain)
            bad = bool(certain)
        elif it["label"] == "error":
            stats["errors"] += 1
            stats["hit"] += bool(certain)
            tagged = bool(certain) and certain[0]["tag"] in it.get("expected_tags", [])
            stats["tag_ok"] += tagged
            bad = not tagged
        else:
            stats["amb"] += 1
            stats["amb_ok"] += not certain
            bad = bool(certain)
        if bad:
            print("MISS", it["label"], it["sentence"], [(i["tag"], i["certainty"]) for i in out["issues"]])
    print(stats, models, f"not measured: {sum(it['sentence'] not in cache for it in items)}")
    assert stats["valid"] / len(items) >= 0.98
    assert stats["fp"] / max(1, stats["correct"]) <= 0.05
    assert stats["hit"] / max(1, stats["errors"]) >= 0.85
    assert stats["tag_ok"] / max(1, stats["errors"]) >= 0.80
    assert stats["amb_ok"] / max(1, stats["amb"]) >= 0.80
