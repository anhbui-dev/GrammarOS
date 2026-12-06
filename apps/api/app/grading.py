"""T1/T2 grading, PRD 20. Pure functions; AI fallback lives in routes."""

import re
import unicodedata

CONTRACTIONS = {
    "it's": "it is",
    "that's": "that is",
    "there's": "there is",
    "he's": "he is",
    "she's": "she is",
    "what's": "what is",
    "i'm": "i am",
    "you're": "you are",
    "we're": "we are",
    "they're": "they are",
    "i've": "i have",
    "you've": "you have",
    "we've": "we have",
    "they've": "they have",
    "i'd": "i would",
    "you'd": "you would",
    "he'd": "he would",
    "she'd": "she would",
    "we'd": "we would",
    "they'd": "they would",
    "i'll": "i will",
    "you'll": "you will",
    "he'll": "he will",
    "she'll": "she will",
    "we'll": "we will",
    "they'll": "they will",
    "isn't": "is not",
    "aren't": "are not",
    "wasn't": "was not",
    "weren't": "were not",
    "don't": "do not",
    "doesn't": "does not",
    "didn't": "did not",
    "haven't": "have not",
    "hasn't": "has not",
    "hadn't": "had not",
    "won't": "will not",
    "wouldn't": "would not",
    "can't": "cannot",
    "couldn't": "could not",
    "shouldn't": "should not",
    "mustn't": "must not",
}
# shortcut: small US->GB list; extend when a real answer is marked wrong for spelling variety only.
US_GB = {
    "color": "colour",
    "favorite": "favourite",
    "behavior": "behaviour",
    "center": "centre",
    "organize": "organise",
    "realize": "realise",
    "recognize": "recognise",
    "analyze": "analyse",
    "traveled": "travelled",
    "traveling": "travelling",
    "program": "programme",
    "labor": "labour",
    "neighbor": "neighbour",
    "license": "licence",
    "defense": "defence",
    "apologize": "apologise",
}
_CONTRACTION_RE = re.compile(r"\b(" + "|".join(re.escape(k) for k in CONTRACTIONS) + r")\b")
_US_RE = re.compile(r"\b(" + "|".join(US_GB) + r")\b")


def normalize(text: str, keep_case: bool = False) -> str:
    """20.4: whitespace, curly quotes, case, contractions, US/GB spelling, final punctuation."""
    t = unicodedata.normalize("NFC", text)
    t = t.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    t = re.sub(r"\s+", " ", t).strip()
    if not keep_case:
        t = t.lower()
    t = _CONTRACTION_RE.sub(lambda m: CONTRACTIONS[m.group(1)], t)
    t = _US_RE.sub(lambda m: US_GB[m.group(1)], t)
    t = re.sub(r"\s+([,.;:!?])", r"\1", t)
    return t.rstrip(".!?").strip()


def grade_t1(ex_type: str, key: dict, response: str) -> str:
    """Returns correct | correct_alt | incorrect."""
    if ex_type == "mcq":
        return "correct" if response.strip() == str(key["answer"]).strip() else "incorrect"
    r = normalize(response)
    if r == normalize(str(key["answer"])):
        return "correct"
    if any(r == normalize(a) for a in key.get("accepted_answers", [])):
        return "correct_alt"
    return "incorrect"


def grade_t2(key: dict, response: str) -> str:
    """List match first; then required_pattern decides whether AI fallback is worth trying.

    Returns correct | correct_alt | incorrect | needs_ai.
    """
    res = grade_t1("text", key, response)
    if res != "incorrect":
        return res
    pattern = key.get("required_pattern")
    if pattern and not re.search(pattern, response, re.IGNORECASE):
        return "incorrect"  # target structure missing: wrong without spending tokens
    return "needs_ai"


HINT_RATING_CAP = {0: 4, 1: 3, 2: 2, 3: 1}  # 20.5: Easy=4, Good=3, Hard=2, Again=1


def suggested_rating(result: str, hint_level: int, self_rating: int | None = None) -> int | None:
    """22.2: rating from result, hint level and the learner's own rating. None = do not schedule."""
    if result == "unclear" and self_rating is None:
        return None
    if result == "incorrect":
        return 1
    base = self_rating if self_rating is not None else 3
    return max(1, min(base, HINT_RATING_CAP.get(hint_level, 1)))
