from app.grading import grade_t1, grade_t2, normalize, suggested_rating


def test_normalize():
    assert normalize("  It’s   a Colour.  ") == normalize("it is a color")
    assert normalize("I haven't seen Lan") == "i have not seen lan"


def test_grade_t1():
    assert grade_t1("mcq", {"answer": "has"}, "has") == "correct"
    assert grade_t1("mcq", {"answer": "has"}, "have") == "incorrect"
    assert grade_t1("gap_fill", {"answer": "have not seen"}, "haven't seen") == "correct"
    assert grade_t1("gap_fill", {"answer": "travelled"}, "traveled") == "correct"
    key = {"answer": "She has lived here.", "accepted_answers": ["She has been living here."]}
    assert grade_t1("text", key, "she has been living here") == "correct_alt"


def test_grade_t2_pattern_gate():
    key = {"answer": "I have learned English for five years.", "required_pattern": r"^\s*I have\b.*\bfor five years"}
    assert grade_t2(key, "I have learned English for five years") == "correct"
    assert grade_t2(key, "I learned English five years ago.") == "incorrect"  # no AI spend
    assert grade_t2(key, "I have practised English for five years.") == "needs_ai"


def test_hint_caps_rating():
    assert suggested_rating("correct", 0, 4) == 4
    assert suggested_rating("correct", 1, 4) == 3
    assert suggested_rating("correct", 2) == 2
    assert suggested_rating("correct", 3) == 1
    assert suggested_rating("incorrect", 0, 4) == 1
    assert suggested_rating("unclear", 0) is None
