"""Every lesson's answer keys must be consistent with the grader, so a correct learner answer is never marked wrong."""

import re

import pytest

from app.content_ops import load_all, load_roadmap
from app.grading import grade_t1, grade_t2, normalize

LESSONS = load_all()
EXERCISES = [(d["id"], e) for _, d in LESSONS for e in d.get("exercises", []) if e["type"] != "concept"]


@pytest.mark.parametrize("gp_id,e", EXERCISES, ids=[f"{g}:{e['id']}" for g, e in EXERCISES])
def test_answer_key_grades_itself_correct(gp_id, e):
    t = e["type"]
    if t == "production":
        assert e.get("model_answer"), "production needs a model answer"
        return
    answers = [str(e["answer"])] + [str(a) for a in e.get("accepted_answers", [])]
    assert all(normalize(a) for a in answers), "an accepted answer is empty after normalising"
    if t == "mcq":
        assert str(e["answer"]) in [str(o) for o in e["options"]]
        return
    for a in answers:
        got = grade_t1(t, e, a) if t == "gap_fill" else grade_t2(e, a)
        assert got in ("correct", "correct_alt"), f"{a!r} graded {got}"
        if pat := e.get("required_pattern"):
            assert re.search(pat, a, re.IGNORECASE), f"required_pattern rejects accepted answer {a!r}"
    if t == "error_correction" and e.get("sentence"):
        assert grade_t1("text", e, e["sentence"]) == "incorrect", "the wrong sentence itself is accepted"


def test_every_lesson_is_on_the_roadmap():
    planned = {it["id"] for st in load_roadmap() for it in st["items"]}
    assert {d["id"] for _, d in LESSONS} <= planned
