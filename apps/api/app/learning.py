"""Review scheduling (FSRS), queue order, mastery and error lifecycle. PRD 21.4, 22."""

import uuid
from datetime import UTC, datetime, timedelta

from fsrs import Card, Rating, Scheduler
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import Attempt, ErrorRecord, Exercise, GrammarPoint, Mastery, ReviewItem, ReviewLog

scheduler = Scheduler()  # library defaults, desired_retention ~0.9 (22.2)

MAX_NEW_PER_DAY = 15
MAX_REVIEWS_PER_DAY = 60
MIN_PER_ITEM = 1.5  # rough minutes per review item, for the 15/30/60 focus modes
GRAMMAR_ITEMS = ("concept", "skill", "error")  # idea/collocation items belong to the Knowledge Base quiz
VISIBLE = ["draft", "source_checked", "reviewed", "published"]  # needs_update is hidden (19.6)


def utcnow() -> datetime:
    return datetime.now(UTC)


# ---------- FSRS wrapper ----------


def new_item(db: Session, user_id, item_type: str, *, grammar_point_id=None, facet=None, error_record_id=None, ref_id=None):
    card = Card()
    item = ReviewItem(
        user_id=user_id,
        item_type=item_type,
        grammar_point_id=grammar_point_id,
        facet=facet,
        error_record_id=error_record_id,
        ref_id=ref_id,
        fsrs_state=card.to_dict(),
        due_at=card.due,
    )
    db.add(item)
    return item


def ensure_items_for_point(db: Session, user_id, gp_id: str) -> None:
    """After the core lesson: one concept item and one skill item per facet (22.1)."""
    have = {
        (i.item_type, i.facet)
        for i in db.scalars(
            select(ReviewItem).where(
                ReviewItem.user_id == user_id,
                ReviewItem.grammar_point_id == gp_id,
                ReviewItem.item_type.in_(["concept", "skill"]),
            )
        )
    }
    for t, f in [("concept", None), ("skill", "recognition"), ("skill", "production")]:
        if (t, f) not in have:
            new_item(db, user_id, t, grammar_point_id=gp_id, facet=f)


def apply_rating(db: Session, item: ReviewItem, rating: int, *, attempt: Attempt | None = None) -> ReviewLog:
    before = dict(item.fsrs_state)
    card = Card.from_dict(before)
    n = utcnow()
    elapsed_days = (n - card.last_review).total_seconds() / 86400 if card.last_review else 0.0
    card, _ = scheduler.review_card(card, Rating(rating), review_datetime=n)
    item.fsrs_state = card.to_dict()
    item.due_at = card.due
    entry = ReviewLog(
        item_id=item.id,
        attempt_id=attempt.id if attempt else None,
        rating=rating,
        state_before=before,
        state_after=item.fsrs_state,
        elapsed_days=elapsed_days,
        elapsed_ms=attempt.latency_ms if attempt else None,
        hint_level=attempt.hint_level if attempt else 0,
        grading_tier=attempt.grading_tier if attempt else None,
        reviewed_at=n,
    )
    db.add(entry)
    return entry


def preview(item: ReviewItem) -> dict[int, datetime]:
    """Next due date for each rating, so the rating buttons can say 'lần sau: 3 ngày' (28.5)."""
    n = utcnow()
    return {
        r: scheduler.review_card(Card.from_dict(item.fsrs_state), Rating(r), review_datetime=n)[0].due for r in (1, 2, 3, 4)
    }


# ---------- queue (22.3) ----------


def recurring_tags(db: Session, user_id, now: datetime | None = None) -> dict[str, int]:
    """21.4: same tag in >= 3 different sentences within 30 days."""
    now = now or utcnow()
    rows = db.execute(
        select(ErrorRecord.tag, func.count(func.distinct(ErrorRecord.source_text)))
        .where(
            ErrorRecord.user_id == user_id,
            ErrorRecord.certainty == "error",
            ErrorRecord.last_seen_at >= now - timedelta(days=30),
        )
        .group_by(ErrorRecord.tag)
    ).all()
    return {tag: n for tag, n in rows if n >= 3}


def build_queue(db: Session, user_id, minutes: int | None = None, now: datetime | None = None) -> list[dict]:
    now = now or utcnow()
    due = list(
        db.scalars(
            select(ReviewItem).where(
                ReviewItem.user_id == user_id, ReviewItem.due_at <= now, ReviewItem.item_type.in_(GRAMMAR_ITEMS)
            )
        )
    )
    recurring = recurring_tags(db, user_id, now)
    states = {m.grammar_point_id: m.state for m in db.scalars(select(Mastery).where(Mastery.user_id == user_id))}
    err_tags = {}
    if ids := [i.error_record_id for i in due if i.error_record_id]:
        err_tags = dict(db.execute(select(ErrorRecord.id, ErrorRecord.tag).where(ErrorRecord.id.in_(ids))).all())
    reviewed_today = db.scalar(
        select(func.count(ReviewLog.id))
        .join(ReviewItem)
        .where(ReviewItem.user_id == user_id, ReviewLog.reviewed_at >= now.replace(hour=0, minute=0, second=0))
    )

    def rank(i: ReviewItem):
        if i.item_type == "error" and err_tags.get(i.error_record_id) in recurring:
            group = 0
        elif states.get(i.grammar_point_id) == "lapsed":
            group = 2
        elif i.item_type == "error" or Card.from_dict(i.fsrs_state).last_review:
            group = 1  # overdue reviews
        else:
            group = 3  # new cards
        return (group, 0 if i.facet == "production" else 1, i.due_at)

    due.sort(key=rank)
    if catching_up(db, user_id, now) and any(rank(i)[0] < 3 for i in due):
        due = [i for i in due if rank(i)[0] < 3]
    out, new_count = [], 0
    for i in due:
        group = rank(i)[0]
        if group == 3:
            if new_count >= MAX_NEW_PER_DAY:
                continue
            new_count += 1
        out.append({"item": i, "priority": group, "recurring": group == 0})
    out = out[: max(0, MAX_REVIEWS_PER_DAY - (reviewed_today or 0))]
    if minutes:
        out = out[: max(1, int(minutes / MIN_PER_ITEM))]  # focus mode cuts from the end only
    return out


def pick_exercise(db: Session, user_id, item: ReviewItem) -> Exercise | None:
    """A fresh variant of the same skill: least recently attempted exercise of that facet (22.1)."""
    if item.item_type == "error":
        return None
    types = {
        "concept": ["concept"],
        "recognition": ["mcq", "gap_fill", "error_correction", "transformation"],
        "production": ["production"],
    }[item.facet or "concept"]
    last = (
        select(Attempt.exercise_id, func.max(Attempt.created_at).label("t"))
        .where(Attempt.user_id == user_id)
        .group_by(Attempt.exercise_id)
        .subquery()
    )
    q = (
        select(Exercise)
        .outerjoin(last, last.c.exercise_id == Exercise.id)
        .where(
            Exercise.grammar_point_id == item.grammar_point_id,
            Exercise.type.in_(types),
            Exercise.phase.in_(["practice", "generated"]),
        )
        .order_by(last.c.t.asc().nulls_first(), Exercise.id)
    )
    return db.scalars(q).first()


# ---------- mastery (22.5) ----------

WEIGHTS = {"understanding": 15, "recognition": 20, "retrieval": 20, "production": 25, "delayed": 20}
MIN_SAMPLES = {"understanding": 1, "recognition": 3, "retrieval": 3, "production": 3, "delayed": 2}
OK = {"correct", "correct_alt"}


CATCH_UP_AFTER = timedelta(days=3)


def catching_up(db: Session, user_id, now: datetime | None = None) -> bool:
    """25.2: back after a few days off. The queue then holds back new cards and the screens say so, with no backlog count."""
    last = db.scalar(
        select(func.max(ReviewLog.reviewed_at))
        .join(ReviewItem)
        .where(ReviewItem.user_id == user_id, ReviewItem.item_type.in_(GRAMMAR_ITEMS))
    )
    return bool(last and (now or utcnow()) - last >= CATCH_UP_AFTER)


def _acc(rows) -> float | None:
    return 100 * sum(r in OK for r in rows) / len(rows) if rows else None


BAND_START, BAND_MAX, BAND_WINDOW = 5.0, 7.5, 20


def band_from(clean: list[bool]) -> float:
    """Oldest first. Each full window of sentences moves the level half a band: up at 80% clean, down under 50%."""
    band = BAND_START
    for i in range(0, len(clean) - BAND_WINDOW + 1, BAND_WINDOW):
        share = sum(clean[i : i + BAND_WINDOW]) / BAND_WINDOW
        band += 0.5 if share >= 0.8 else -0.5 if share < 0.5 else 0
        band = min(max(band, BAND_START), BAND_MAX)
    return band


def example_band(db: Session, user_id) -> float:
    """Level the AI writes its examples at: half a band above the learner. Not an IELTS score and never shown as one.
    Evidence is the AI-checked sentences the learner wrote on the first try without hints."""
    rows = db.execute(
        select(Attempt.result, Attempt.feedback)
        .where(Attempt.user_id == user_id, Attempt.grading_tier == "T3", Attempt.try_no == 1, Attempt.hint_level == 0)
        .order_by(Attempt.created_at)
    )
    clean = [
        r in OK and (f.get("naturalness") or {}).get("level") != "awkward"
        for r, f in rows
        if r != "unclear" and f and "verdict" in f
    ]
    return band_from(clean) + 0.5


def mastery_rows(db: Session, user_id, gp_id: str | None = None) -> tuple[dict, dict]:
    """What mastery needs, newest first, per grammar point: two queries however many points, so /progress stays fast."""
    atts_q = (
        select(Exercise.grammar_point_id, Exercise.type, Attempt.result, Attempt.context, Attempt.try_no, Attempt.hint_level)
        .select_from(Attempt)
        .join(Exercise)
        .where(Attempt.user_id == user_id)
        .order_by(Attempt.created_at.desc())
    )
    delayed_q = (
        select(ReviewItem.grammar_point_id, ReviewLog.rating)
        .select_from(ReviewLog)
        .join(ReviewItem)
        .where(ReviewItem.user_id == user_id, ReviewLog.elapsed_days >= 7)
        .order_by(ReviewLog.reviewed_at.desc())
    )
    if gp_id:
        atts_q = atts_q.where(Exercise.grammar_point_id == gp_id)
        delayed_q = delayed_q.where(ReviewItem.grammar_point_id == gp_id)
    atts: dict = {}
    delayed: dict = {}
    for row in db.execute(atts_q):
        atts.setdefault(row.grammar_point_id, []).append(row)
    for gid, rating in db.execute(delayed_q):
        delayed.setdefault(gid, []).append(rating)
    return atts, delayed


def mastery_components(db: Session, user_id, gp_id: str, rows: tuple[dict, dict] | None = None) -> dict:
    atts, ratings = rows or mastery_rows(db, user_id, gp_id)

    def recent(types, n, first_try_no_hint=False, exclude_unclear=False, unlabeled=False):
        return [
            a.result
            for a in atts.get(gp_id, [])
            if a.type in types
            # lesson screens show the grammar name; only lab/review/placement count (22.5)
            and not (unlabeled and a.context == "lesson")
            and not (first_try_no_hint and (a.try_no != 1 or a.hint_level != 0))
            and not (exclude_unclear and a.result == "unclear")
        ][:n]

    data = {
        "understanding": recent(["concept"], 1, exclude_unclear=True),
        "recognition": recent(["mcq"], 10, exclude_unclear=True, unlabeled=True),
        "retrieval": recent(
            ["gap_fill", "transformation", "error_correction"],
            10,
            first_try_no_hint=True,
            exclude_unclear=True,
            unlabeled=True,
        ),
        "production": recent(["production"], 8, exclude_unclear=True),
    }
    delayed = ratings.get(gp_id, [])[:10]
    comps = {}
    for k, rows in data.items():
        comps[k] = {"value": _acc(rows) if len(rows) >= MIN_SAMPLES[k] else None, "n": len(rows)}
    comps["delayed"] = {
        "value": 100 * sum(r >= 2 for r in delayed) / len(delayed) if len(delayed) >= MIN_SAMPLES["delayed"] else None,
        "n": len(delayed),
    }
    have = {k: v["value"] for k, v in comps.items() if v["value"] is not None}
    score = round(sum(v * WEIGHTS[k] for k, v in have.items()) / sum(WEIGHTS[k] for k in have)) if have else None
    confidence = "low" if len(have) <= 2 else "medium" if len(have) <= 4 else "high"
    return {"components": comps, "score": score, "confidence": confidence if have else None}


def _get_mastery(db: Session, user_id, gp_id: str) -> Mastery:
    m = db.get(Mastery, (user_id, gp_id))
    if m is None:
        m = Mastery(user_id=user_id, grammar_point_id=gp_id, state="not_started")
        db.add(m)
    return m


ORDER = ["not_started", "diagnosed", "learning", "practicing", "provisional_mastered", "mastered"]


def advance(db: Session, user_id, gp_id: str, event: str) -> str:
    """State machine of 22.4. event: diagnostic | lesson_done | attempt."""
    m = _get_mastery(db, user_id, gp_id)
    st = m.state

    def at_least(s):
        nonlocal st
        if st == "lapsed" or ORDER.index(st) < ORDER.index(s):
            st = s

    if event == "diagnostic":
        at_least("diagnosed")
    elif event == "lesson_done":
        at_least("learning")
    has_production = db.scalar(
        select(func.count(Attempt.id))
        .join(Exercise)
        .where(Attempt.user_id == user_id, Exercise.grammar_point_id == gp_id, Exercise.type == "production")
    )
    if has_production and st in ("learning", "lapsed"):
        st = "practicing"  # lapsed returns to practicing on the next production (22.4)

    mc = mastery_components(db, user_id, gp_id)
    c = mc["components"]
    prod_ok = db.scalar(
        select(func.count(Attempt.id))
        .join(Exercise)
        .where(
            Attempt.user_id == user_id,
            Exercise.grammar_point_id == gp_id,
            Exercise.type == "production",
            Attempt.result.in_(OK),
            Attempt.hint_level == 0,
        )
    )
    unlabeled = [c["recognition"]["value"], c["retrieval"]["value"]]
    if (
        st == "practicing"
        and (mc["score"] or 0) >= 80
        and all(v is not None and v >= 80 for v in unlabeled)
        and prod_ok >= 3
    ):
        st = "provisional_mastered"
    # 'mastered' also needs correct use in >= 1 real piece of writing (Writing Studio check)
    if st == "provisional_mastered" and m.writing_evidence_at:
        st = "mastered"
    if st in ("provisional_mastered", "mastered"):
        d = c["delayed"]["value"]
        gp = db.get(GrammarPoint, gp_id)
        tags = gp.error_tags if gp else []
        relapses = (
            db.scalar(
                select(func.count(ErrorRecord.id)).where(
                    ErrorRecord.user_id == user_id,
                    ErrorRecord.tag.in_(tags),
                    ErrorRecord.certainty == "error",
                    ErrorRecord.last_seen_at >= utcnow() - timedelta(days=14),
                )
            )
            if tags
            else 0
        )
        if (d is not None and d < 60) or relapses >= 2:
            st = "lapsed"
    m.state = st
    return st


# ---------- error lifecycle (21.4) ----------


def record_error(
    db: Session,
    user_id,
    *,
    attempt: Attempt | None,
    source_text: str,
    corrected_text: str,
    span: str,
    tag: str,
    severity: str,
    certainty: str,
    explanation: str,
    grammar_point_id: str | None,
    source_type: str = "exercise",
    writing_draft_id=None,
) -> ErrorRecord:
    n = utcnow()
    existing = db.scalars(
        select(ErrorRecord).where(
            ErrorRecord.user_id == user_id, ErrorRecord.tag == tag, ErrorRecord.source_text == source_text
        )
    ).first()
    if existing:
        existing.last_seen_at = n
        existing.writing_draft_id = writing_draft_id or existing.writing_draft_id
        return existing
    if certainty == "error":  # stable -> fixing when the same tag reappears
        for old in db.scalars(
            select(ErrorRecord).where(ErrorRecord.user_id == user_id, ErrorRecord.tag == tag, ErrorRecord.status == "stable")
        ):
            old.status = "fixing"
    rec = ErrorRecord(
        id=uuid.uuid4(),
        user_id=user_id,
        attempt_id=attempt.id if attempt else None,
        source_text=source_text,
        corrected_text=corrected_text,
        span=span,
        tag=tag,
        severity=severity,
        certainty=certainty,
        explanation=explanation,
        grammar_point_id=grammar_point_id,
        source_type=source_type,
        writing_draft_id=writing_draft_id,
        first_seen_at=n,
        last_seen_at=n,
    )
    db.add(rec)
    if certainty == "error":  # only real errors are scheduled (21.3)
        db.flush()
        new_item(db, user_id, "error", grammar_point_id=grammar_point_id, error_record_id=rec.id)
    return rec


def update_error_status(db: Session, rec: ErrorRecord) -> None:
    """new -> fixing after a correct rewrite; fixing -> stable after >= 3 correct new contexts over
    >= 2 sessions >= 14 days apart."""
    if rec.status == "new" and rec.rewrite_sentence:
        rec.status = "fixing"
    if rec.status == "fixing":
        times = list(
            db.scalars(
                select(ReviewLog.reviewed_at)
                .join(ReviewItem)
                .where(ReviewItem.error_record_id == rec.id, ReviewLog.rating >= 3)
                .order_by(ReviewLog.reviewed_at)
            )
        )
        if len(times) >= 3 and (times[-1] - times[0]) >= timedelta(days=14):
            rec.status = "stable"


def gp_for_tag(db: Session, tag: str) -> GrammarPoint | None:
    for gp in db.scalars(select(GrammarPoint).where(GrammarPoint.review_status.in_(VISIBLE))):
        if tag in gp.error_tags:
            return gp
    return None


def record_writing_evidence(db: Session, user_id, gp_ids: set[str]) -> None:
    """A Writing Studio check found these structures used correctly in real writing."""
    for gp_id in gp_ids:
        _get_mastery(db, user_id, gp_id).writing_evidence_at = utcnow()
        db.flush()
        advance(db, user_id, gp_id, "attempt")
