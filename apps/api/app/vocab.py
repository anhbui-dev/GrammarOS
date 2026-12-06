"""Vocab bank: the learner's own words and chunks, sorted into Knowledge Base topics and recalled by using
several chunks together in one short answer (FSRS-scheduled like the other review items)."""

import random
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from . import ai, learning
from .auth import current_user
from .db import get_db
from .grading import normalize
from .models import Attempt, IdeaCluster, ReviewItem, Topic, User, VocabChunk

router = APIRouter(prefix="/api/v1/vocab", dependencies=[Depends(current_user)])
ai_on = ai.enabled_for
MAX_ITEMS = 30
COMBINE = 3  # chunks per practice round


def _topics(db: Session) -> dict[str, str]:
    rows = db.scalars(select(Topic).where(Topic.review_status.in_(learning.VISIBLE)).order_by(Topic.order))
    return {t.id: t.title for t in rows}


def _items(db: Session, user: User) -> dict[str, ReviewItem]:
    rows = db.scalars(select(ReviewItem).where(ReviewItem.user_id == user.id, ReviewItem.item_type == "chunk"))
    return {i.ref_id: i for i in rows}


def _out(c: VocabChunk, item: ReviewItem | None) -> dict:
    return {
        "id": str(c.id),
        "source_text": c.source_text,
        "chunk": c.chunk,
        "converted": c.converted,
        "pos": c.pos,
        "meaning_vi": c.meaning_vi,
        "example": c.example,
        "topic_id": c.topic_id,
        "my_sentence": c.my_sentence,
        "due_at": item.due_at if item else None,
        "created_at": c.created_at,
    }


@router.get("")
def list_chunks(user: User = Depends(current_user), db: Session = Depends(get_db)):
    items = _items(db, user)
    rows = db.scalars(select(VocabChunk).where(VocabChunk.user_id == user.id).order_by(VocabChunk.created_at.desc()))
    now = learning.utcnow()
    return {
        "topics": [
            {"id": t.id, "title": t.title_vi or t.title}
            for t in db.scalars(select(Topic).where(Topic.review_status.in_(learning.VISIBLE)).order_by(Topic.order))
        ],
        "chunks": [_out(c, items.get(str(c.id))) for c in rows],
        "due": sum(1 for i in items.values() if i.due_at <= now),
    }


class AddIn(BaseModel):
    text: str = Field(min_length=1, max_length=3000)


@router.post("")
def add_chunks(body: AddIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not ai_on(user):
        raise HTTPException(409, "AI đang tắt. Bật lại trong Cài đặt để thêm từ vựng.")
    have = {
        normalize(x)
        for c in db.scalars(select(VocabChunk).where(VocabChunk.user_id == user.id))
        for x in (c.chunk, c.source_text)
    }
    inputs, skipped = [], []
    for raw in body.text.replace("\n", ",").split(","):
        s = " ".join(raw.split()).strip(" .;")
        if not s:
            continue
        if normalize(s) in have or normalize(s) in {normalize(x) for x in inputs}:
            skipped.append(s)
        else:
            inputs.append(s[:120])
    if len(inputs) > MAX_ITEMS:
        raise HTTPException(422, f"Mỗi lần thêm tối đa {MAX_ITEMS} từ hoặc cụm từ.")
    if not inputs:
        return {"added": [], "skipped": skipped}
    try:
        made = ai.make_chunks(db, inputs, _topics(db))
    except ai.AIUnavailable:
        raise HTTPException(503, "AI chưa xử lý được lúc này. Bạn thử lại sau ít phút nhé.") from None
    added = []
    for src, m in zip(inputs, made, strict=True):
        c = VocabChunk(user_id=user.id, source_text=src, **m)
        db.add(c)
        db.flush()
        added.append((c, learning.new_item(db, user.id, "chunk", ref_id=str(c.id))))
    db.commit()
    return {"added": [_out(c, i) for c, i in added], "skipped": skipped}


class PatchIn(BaseModel):
    topic_id: str | None = None


@router.patch("/{chunk_id}")
def move_chunk(chunk_id: uuid.UUID, body: PatchIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = _own(db, user, chunk_id)
    if body.topic_id is not None and body.topic_id not in _topics(db):
        raise HTTPException(422, "Không có chủ đề này")
    c.topic_id = body.topic_id
    db.commit()
    return {"ok": True}


@router.delete("/{chunk_id}")
def delete_chunk(chunk_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = _own(db, user, chunk_id)
    db.execute(delete(ReviewItem).where(ReviewItem.user_id == user.id, ReviewItem.ref_id == str(c.id)))
    db.delete(c)
    db.commit()
    return {"ok": True}


def _own(db: Session, user: User, chunk_id: uuid.UUID) -> VocabChunk:
    c = db.get(VocabChunk, chunk_id)
    if c is None or c.user_id != user.id:
        raise HTTPException(404, "Không tìm thấy cụm từ")
    return c


# ---------- practice: use several chunks of one topic together ----------


@router.get("/practice")
def practice(topic_id: str | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Up to 3 chunks of one topic, the most overdue first, plus a real question from that topic if there is one."""
    items = _items(db, user)
    rows = db.scalars(select(VocabChunk).where(VocabChunk.user_id == user.id)).all()
    rows.sort(key=lambda c: items[str(c.id)].due_at if str(c.id) in items else learning.utcnow())
    if topic_id == "other":  # chunks that fit no topic
        topic_id = None
    elif topic_id is None and rows:
        topic_id = rows[0].topic_id  # the topic of the most overdue chunk
    pick = [c for c in rows if c.topic_id == topic_id][:COMBINE]
    questions = (
        [
            q
            for cl in db.scalars(select(IdeaCluster).where(IdeaCluster.topic_id == topic_id))
            for q in cl.data.get("questions", [])
        ]
        if topic_id
        else []
    )
    q = random.choice(questions) if questions else None
    return {
        "topic_id": topic_id,
        "chunks": [_out(c, items.get(str(c.id))) for c in pick],
        "question": (q.get("text") if isinstance(q, dict) else q) or "",
    }


class CombineIn(BaseModel):
    chunk_ids: list[uuid.UUID] = Field(min_length=1, max_length=5)
    text: str = Field(min_length=1, max_length=2000)
    question: str = Field(default="", max_length=1000)


@router.post("/practice")
def check_practice(body: CombineIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not ai_on(user):
        raise HTTPException(409, "AI đang tắt. Bật lại trong Cài đặt để luyện từ vựng.")
    chunks = {str(i): _own(db, user, i) for i in body.chunk_ids}
    try:
        out = ai.check_combination(db, {k: c.chunk for k, c in chunks.items()}, body.question, body.text)
    except ai.AIUnavailable:
        raise HTTPException(503, "AI chưa chấm được lúc này. Bạn thử lại sau ít phút nhé.") from None
    ok = {r["id"]: r["used"] and r["correct"] for r in out["chunks"]}
    att = Attempt(
        user_id=user.id,
        response=body.text,
        result="correct" if all(ok.values()) else "incorrect",
        grading_tier="T3",
        context="vocab",
        feedback={**out, "question": body.question},
    )
    db.add(att)
    db.flush()
    items = _items(db, user)
    for k, c in chunks.items():
        if ok[k]:
            c.my_sentence = body.text
        if item := items.get(k):
            learning.apply_rating(db, item, 3 if ok[k] else 1, attempt=att)  # Good / Again
    db.commit()
    return {**out, "next_due": {k: items[k].due_at for k in chunks if k in items}}
