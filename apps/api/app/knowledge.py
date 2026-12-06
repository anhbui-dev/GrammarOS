"""Knowledge Base (MVP 2, PRD 3C, 6, 12): topics, idea clusters, search, favourites, active-recall quiz."""

import re
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from . import learning
from .auth import current_user
from .db import get_db
from .grading import normalize
from .models import Attempt, Favorite, GrammarPoint, IdeaCluster, ReviewItem, Source, Topic, User, WritingPrompt

router = APIRouter(prefix="/api/v1/knowledge", dependencies=[Depends(current_user)])
QUIZ_KINDS = ("idea", "collocation")


def clusters_of(db: Session, topic_id: str | None = None) -> list[IdeaCluster]:
    q = select(IdeaCluster).order_by(IdeaCluster.topic_id, IdeaCluster.order)
    if topic_id:
        q = q.where(IdeaCluster.topic_id == topic_id)
    return [c for c in db.scalars(q) if not c.data.get("retired")]


def visible_topic(db: Session, topic_id: str) -> Topic:
    t = db.get(Topic, topic_id)
    if t is None or t.review_status not in learning.VISIBLE:
        raise HTTPException(404, "Không tìm thấy chủ đề")
    return t


def resolve(db: Session, ref_id: str) -> tuple[str, IdeaCluster, dict | None] | None:
    """ref_id -> (kind, cluster, collocation/pattern dict or None for the idea itself)."""
    c = db.get(IdeaCluster, ref_id.split(":")[0])
    if c is None or c.data.get("retired"):
        return None
    if ":" not in ref_id:
        return "idea", c, None
    for kind, key in (("collocation", "collocations"), ("pattern", "sentence_patterns")):
        for x in c.data.get(key, []):
            if x["id"] == ref_id:
                return kind, c, x
    return None


def cluster_out(c: IdeaCluster, gps: dict[str, str], favs: set[str]) -> dict:
    d = c.data
    return {
        "id": c.id,
        "topic_id": c.topic_id,
        "essay_types": c.essay_types,
        "grammar": [{"id": g, "title": gps[g]} for g in c.grammar_ids if g in gps],
        "favorite": c.id in favs,
        **{k: v for k, v in d.items() if k not in ("collocations", "sentence_patterns")},
        "collocations": [{**x, "favorite": x["id"] in favs} for x in d.get("collocations", [])],
        "sentence_patterns": [{**x, "favorite": x["id"] in favs} for x in d.get("sentence_patterns", [])],
    }


def _favs(db: Session, user: User) -> set[str]:
    return set(db.scalars(select(Favorite.ref_id).where(Favorite.user_id == user.id)))


def _gp_titles(db: Session) -> dict[str, str]:
    return dict(
        db.execute(select(GrammarPoint.id, GrammarPoint.title).where(GrammarPoint.review_status.in_(learning.VISIBLE))).all()
    )


def _due_quiz(db: Session, user: User):
    return select(ReviewItem).where(
        ReviewItem.user_id == user.id, ReviewItem.item_type.in_(QUIZ_KINDS), ReviewItem.due_at <= learning.utcnow()
    )


@router.get("/topics")
def topics(user: User = Depends(current_user), db: Session = Depends(get_db)):
    counts = dict(db.execute(select(IdeaCluster.topic_id, func.count()).group_by(IdeaCluster.topic_id)).all())
    rows = db.scalars(select(Topic).where(Topic.review_status.in_(learning.VISIBLE)).order_by(Topic.order))
    favs = _favs(db, user)
    fav_rows = []
    for ref in sorted(favs):
        if r := resolve(db, ref):
            kind, c, x = r
            fav_rows.append(
                {
                    "ref_id": ref,
                    "kind": kind,
                    "topic_id": c.topic_id,
                    "cluster_id": c.id,
                    "text": c.data["claim"] if x is None else x.get("phrase") or x.get("example"),
                }
            )
    return {
        "topics": [
            {
                "id": t.id,
                "title": t.title,
                "title_vi": t.title_vi,
                "review_status": t.review_status,
                "clusters": counts.get(t.id, 0),
            }
            for t in rows
        ],
        "favorites": fav_rows,
        "quiz_due": len(db.scalars(_due_quiz(db, user)).all()),
    }


@router.get("/topics/{topic_id}")
def topic(topic_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    t = visible_topic(db, topic_id)
    gps, favs = _gp_titles(db), _favs(db, user)
    srcs = db.scalars(select(Source).where(Source.id.in_(t.source_ids))).all()
    prompts = db.scalars(select(WritingPrompt).where(WritingPrompt.topic_id == t.id).order_by(WritingPrompt.order))
    return {
        "id": t.id,
        "title": t.title,
        "title_vi": t.title_vi,
        "review_status": t.review_status,
        "reviewer_note": t.reviewer_note,
        "last_verified_at": t.last_verified_at,
        "core_concepts": t.core_concepts,
        "sources": [{"id": s.id, "publisher": s.publisher, "title": s.title, "url": s.url} for s in srcs],
        "clusters": [cluster_out(c, gps, favs) for c in clusters_of(db, t.id)],
        "prompts": [{"id": p.id, "task": p.task, "kind": p.kind, "text": p.text} for p in prompts],
    }


@router.get("/search")
def search(
    q: str = "",
    function: str | None = None,
    essay_type: str | None = None,
    topic: str | None = None,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    """Search by topic, idea and language function (MVP 2). Every word of q must appear."""
    terms = [t for t in re.split(r"\s+", q.lower().strip()) if t][:8]
    visible = set(db.scalars(select(Topic.id).where(Topic.review_status.in_(learning.VISIBLE))))
    gps, favs = _gp_titles(db), _favs(db, user)
    hits = []
    for c in clusters_of(db, topic):
        if c.topic_id not in visible or (essay_type and essay_type not in c.essay_types):
            continue
        if not all(t in c.search_text for t in terms):
            continue
        out = cluster_out(c, gps, favs)
        if function:
            out["sentence_patterns"] = [x for x in out["sentence_patterns"] if x["function"] == function]
            if not out["sentence_patterns"]:
                continue
        hits.append(out)
    return {"items": hits[:50]}


class FavIn(BaseModel):
    ref_id: str = Field(max_length=200)


@router.post("/favorites")
def add_favorite(body: FavIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = resolve(db, body.ref_id)
    if r is None:
        raise HTTPException(404, "Không tìm thấy mục này")
    kind = r[0]
    if db.get(Favorite, (user.id, body.ref_id)) is None:
        db.add(Favorite(user_id=user.id, ref_id=body.ref_id, kind=kind))
        if kind in QUIZ_KINDS:  # saved ideas and collocations go into the active-recall quiz
            learning.new_item(db, user.id, kind, ref_id=body.ref_id)
        db.commit()
    return {"ok": True}


@router.delete("/favorites/{ref_id}")
def remove_favorite(ref_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.execute(delete(Favorite).where(Favorite.user_id == user.id, Favorite.ref_id == ref_id))
    db.execute(delete(ReviewItem).where(ReviewItem.user_id == user.id, ReviewItem.ref_id == ref_id))
    db.commit()
    return {"ok": True}


# ---------- active-recall quiz (MVP 2): learner answers first, the card is shown only after ----------


def _blank(example: str, phrase: str) -> str:
    return re.sub(re.escape(phrase), "___", example, count=1, flags=re.I)


def _question(item: ReviewItem, kind: str, c: IdeaCluster, x: dict | None) -> dict:
    base = {"id": str(item.id), "kind": kind, "topic_id": c.topic_id}
    if kind == "idea":
        return {**base, "claim": c.data["claim"]}
    return {
        **base,
        "meaning_vi": x["meaning_vi"],
        "pattern": x.get("pattern", ""),
        "example_blank": _blank(x.get("example", ""), x["phrase"]),
    }


@router.get("/quiz")
def quiz(user: User = Depends(current_user), db: Session = Depends(get_db)):
    out = []
    for item in db.scalars(_due_quiz(db, user).order_by(ReviewItem.due_at).limit(20)):
        if r := resolve(db, item.ref_id or ""):
            out.append(_question(item, r[0], r[1], r[2]))
    return {"items": out}


class QuizAnswerIn(BaseModel):
    response: str = Field(max_length=2000)


@router.post("/quiz/{item_id}/answer")
def quiz_answer(item_id: uuid.UUID, body: QuizAnswerIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = db.get(ReviewItem, item_id)
    if item is None or item.user_id != user.id or item.item_type not in QUIZ_KINDS:
        raise HTTPException(404, "Không tìm thấy thẻ")
    r = resolve(db, item.ref_id or "")
    if r is None:
        raise HTTPException(404, "Nội dung của thẻ này đã bị gỡ")
    if not body.response.strip():
        raise HTTPException(422, "Hãy tự trả lời trước khi xem đáp án")
    kind, c, x = r
    if kind == "collocation":
        tier = "T2"
        result = "correct" if normalize(body.response) == normalize(x["phrase"]) else "incorrect"
        card = {"phrase": x["phrase"], "example": x.get("example", ""), "meaning_vi": x["meaning_vi"]}
    else:  # an idea is explained in the learner's own words: they compare and rate themself
        tier, result = "self", "unclear"
        card = {
            k: c.data.get(k, "")
            for k in ("claim", "explanation", "mechanism", "consequence", "example", "limitation", "counterargument")
        }
    att = Attempt(
        user_id=user.id,
        response=body.response,
        result=result,
        grading_tier=tier,
        context="knowledge",
        feedback={"ref_id": item.ref_id},
    )
    db.add(att)
    db.commit()
    return {"attempt_id": str(att.id), "result": result, "card": card, "max_rating": 1 if result == "incorrect" else 4}


class QuizRateIn(BaseModel):
    rating: int = Field(ge=1, le=4)
    attempt_id: uuid.UUID


@router.post("/quiz/{item_id}/rate")
def quiz_rate(item_id: uuid.UUID, body: QuizRateIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = db.get(ReviewItem, item_id)
    att = db.get(Attempt, body.attempt_id)
    if item is None or item.user_id != user.id or item.item_type not in QUIZ_KINDS:
        raise HTTPException(404, "Không tìm thấy thẻ")
    if att is None or att.user_id != user.id or att.feedback.get("ref_id") != item.ref_id:
        raise HTTPException(409, "Hãy trả lời trước khi tự chấm")
    rating = min(body.rating, 1 if att.result == "incorrect" else 4)
    if att.result == "unclear":
        att.result = "correct" if rating >= 2 else "incorrect"
    learning.apply_rating(db, item, rating, attempt=att)
    db.commit()
    return {"rating": rating, "next_due_at": item.due_at}
