"""Writing Studio (MVP 3, PRD 3D, 24): prompt -> analysis -> own ideas -> plan -> text -> feedback -> self-revision.

The learner always tries first: brainstorm help is questions, not ideas; corrections stay hidden until the learner
has revised the text themself (PRD 3D step 8)."""

import re
import uuid
from collections import Counter
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import ai, learning
from .auth import current_user
from .content_ops import merge_guide, visual_text
from .db import get_db
from .grading import normalize
from .knowledge import clusters_of
from .models import (
    BenchmarkEssay,
    ErrorRecord,
    GrammarPoint,
    IdeaCluster,
    User,
    WritingDraft,
    WritingGuide,
    WritingPrompt,
)
from .taxonomy import ERROR_TAGS

router = APIRouter(prefix="/api/v1/writing", dependencies=[Depends(current_user)])
PLAN_KEYS = ("topic_sentence", "explanation", "mechanism", "example", "link_back", "notes")
# shown when AI is off or fails: brainstorm help must not depend on AI
FALLBACK_QUESTIONS = [
    {
        "question_vi": "Ai bị ảnh hưởng nhiều nhất bởi vấn đề trong đề: cá nhân, gia đình, doanh nghiệp hay nhà nước?",
        "angle": "stakeholder",
    },
    {"question_vi": "Vì sao chuyện này xảy ra? Nếu nó tiếp diễn thì 5 năm nữa sẽ ra sao?", "angle": "cause"},
    {"question_vi": "Bạn đã thấy một ví dụ cụ thể nào ở Việt Nam hoặc trong đời sống của mình?", "angle": "example"},
    {"question_vi": "Người có quan điểm ngược lại với bạn sẽ nói gì?", "angle": "counter"},
]


def words(text: str) -> int:
    return len(text.split())


def own_draft(db: Session, user: User, draft_id: uuid.UUID) -> WritingDraft:
    d = db.get(WritingDraft, draft_id)
    if d is None or d.user_id != user.id:
        raise HTTPException(404, "Không tìm thấy bài viết")
    return d


def guide_for(db: Session, task: str, kind: str | None) -> dict | None:
    """General method for the task, merged with the guide for its kind (line graph, opinion essay, ...)."""
    base_id = "task2" if task == "task2" else "letter" if kind == "letter" else "task1"
    base, own = db.get(WritingGuide, base_id), db.get(WritingGuide, kind) if kind else None
    return merge_guide(base.data if base else None, own.data if own else None)


def draft_out(db: Session, d: WritingDraft) -> dict:
    p = db.get(WritingPrompt, d.prompt_id) if d.prompt_id else None
    fb = dict(d.feedback or {})
    if g := fb.get("grammar"):
        g = dict(g)
        if not d.revealed:  # issue locations and reasons only; the learner fixes them first
            g["issues"] = [{k: v for k, v in i.items() if k != "correction"} for i in g.get("issues", [])]
        g["revised"] = normalize(d.text, keep_case=True) != normalize(g.get("text", ""), keep_case=True)
        fb["grammar"] = g
    kb = []
    if d.hint_level >= 2:
        topic = p.topic_id if p else (db.get(IdeaCluster, d.cluster_id).topic_id if d.cluster_id else None)
        kb = (
            [{"id": c.id, "claim": c.data["claim"], "topic_id": c.topic_id} for c in clusters_of(db, topic)] if topic else []
        )
    cluster = db.get(IdeaCluster, d.cluster_id) if d.cluster_id else None
    return {
        "id": str(d.id),
        "mode": d.mode,
        "task": d.task,
        "prompt_id": d.prompt_id,
        "prompt_text": d.prompt_text,
        "kind": p.kind if p else None,
        "visual": p.visual if p else None,
        "guide": guide_for(db, d.task, p.kind if p else None),
        "min_words": p.min_words if p else (80 if d.mode == "paragraph" else 250),
        "cluster": {
            "id": cluster.id,
            "claim": cluster.data["claim"],
            "topic_id": cluster.topic_id,
            "planning_frame": cluster.data.get("planning_frame", []),
        }
        if cluster
        else None,
        "analysis": d.analysis,
        "ideas": d.ideas,
        "stance": d.stance,
        "plan": d.plan,
        "text": d.text,
        "words": words(d.text),
        "hint_level": d.hint_level,
        "hints": d.hints,
        "kb_ideas": kb,
        "feedback": fb,
        "revealed": d.revealed,
        "checked_at": d.checked_at,
        "updated_at": d.updated_at,
    }


@router.get("/prompts")
def prompts(user: User = Depends(current_user), db: Session = Depends(get_db)):
    exam = user.settings.get("exam_type") or "academic"
    rows = db.scalars(
        select(WritingPrompt)
        .where(WritingPrompt.exam.in_(["both", exam]))
        .order_by(WritingPrompt.task.desc(), WritingPrompt.order)
    )
    return {
        "exam": exam,
        "items": [
            {
                "id": p.id,
                "task": p.task,
                "kind": p.kind,
                "topic_id": p.topic_id,
                "text": p.text,
                "visual": p.visual,
                "min_words": p.min_words,
            }
            for p in rows
        ],
    }


@router.get("/guides")
def guides(db: Session = Depends(get_db)):
    return {"items": [g.data for g in db.scalars(select(WritingGuide).order_by(WritingGuide.order))]}


@router.get("/drafts")
def drafts(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(WritingDraft).where(WritingDraft.user_id == user.id).order_by(WritingDraft.updated_at.desc()))
    return {
        "items": [
            {
                "id": str(d.id),
                "mode": d.mode,
                "task": d.task,
                "prompt_text": d.prompt_text,
                "words": words(d.text),
                "checked_at": d.checked_at,
                "updated_at": d.updated_at,
            }
            for d in rows
        ]
    }


class DraftIn(BaseModel):
    prompt_id: str | None = None
    cluster_id: str | None = None
    mode: Literal["essay", "paragraph"] = "essay"


@router.post("/drafts", status_code=201)
def create_draft(body: DraftIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if body.prompt_id:
        p = db.get(WritingPrompt, body.prompt_id)
        if p is None:
            raise HTTPException(404, "Không tìm thấy đề")
        d = WritingDraft(user_id=user.id, prompt_id=p.id, mode=body.mode, task=p.task, prompt_text=p.text)
    elif body.cluster_id:  # Paragraph Builder: develop one argument from the Knowledge Base
        c = db.get(IdeaCluster, body.cluster_id)
        if c is None or c.data.get("retired"):
            raise HTTPException(404, "Không tìm thấy ý tưởng")
        q = (c.data.get("questions") or [c.data["claim"]])[0]
        d = WritingDraft(
            user_id=user.id,
            cluster_id=c.id,
            mode="paragraph",
            task="task2",
            prompt_text=q,
            ideas=[c.data["claim"]],
            stance=c.data["claim"],
        )
    else:
        raise HTTPException(422, "Cần chọn một đề hoặc một ý tưởng")
    d.plan = [dict.fromkeys(PLAN_KEYS, "")]
    db.add(d)
    db.commit()
    return draft_out(db, d)


@router.get("/drafts/{draft_id}")
def get_draft(draft_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return draft_out(db, own_draft(db, user, draft_id))


class PlanPara(BaseModel):
    topic_sentence: str = Field(default="", max_length=1000)
    explanation: str = Field(default="", max_length=1000)
    mechanism: str = Field(default="", max_length=1000)
    example: str = Field(default="", max_length=1000)
    link_back: str = Field(default="", max_length=1000)
    notes: str = Field(default="", max_length=2000)  # Task 1 / letter: notes for one part of the guide's structure


class DraftUpdate(BaseModel):
    analysis: dict[str, str] | None = None
    ideas: list[str] | None = Field(default=None, max_length=30)
    stance: str | None = Field(default=None, max_length=2000)
    plan: list[PlanPara] | None = Field(default=None, max_length=8)
    text: str | None = Field(default=None, max_length=20000)


@router.put("/drafts/{draft_id}")
def update_draft(draft_id: uuid.UUID, body: DraftUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    d = own_draft(db, user, draft_id)
    if body.analysis is not None:
        d.analysis = {k: v[:1000] for k, v in body.analysis.items() if k in ("topic", "instruction", "scope")}
    if body.ideas is not None:
        d.ideas = [i.strip()[:500] for i in body.ideas if i.strip()]
    if body.stance is not None:
        d.stance = body.stance
    if body.plan is not None:
        d.plan = [p.model_dump() for p in body.plan]
    if body.text is not None:
        d.text = body.text
    db.commit()
    return draft_out(db, d)


@router.delete("/drafts/{draft_id}")
def delete_draft(draft_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(own_draft(db, user, draft_id))  # its error records stay in the Error Bank (FK set null)
    db.commit()
    return {"ok": True}


@router.post("/drafts/{draft_id}/brainstorm-hint")
def brainstorm_hint(draft_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Level 1: guiding questions (AI, or a fixed list). Level 2: ideas from the Knowledge Base."""
    d = own_draft(db, user, draft_id)
    if d.hint_level == 0:
        questions, ai_generated = FALLBACK_QUESTIONS[:3], False
        if ai.enabled_for(user):
            try:
                questions, ai_generated = ai.brainstorm_questions(db, d.prompt_text, d.ideas)["questions"], True
            except ai.AIUnavailable:
                pass
        d.hints = {"questions": questions, "ai_generated": ai_generated}
    d.hint_level = min(d.hint_level + 1, 2)
    db.commit()
    return draft_out(db, d)


def _sentence_of(text: str, span: str) -> str:
    for s in re.split(r"(?<=[.!?])\s+|\n+", text):
        if span in s:
            return s.strip()
    return span


class CheckIn(BaseModel):
    kind: Literal["grammar", "rubric"]


@router.post("/drafts/{draft_id}/check")
def check(draft_id: uuid.UUID, body: CheckIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    d = own_draft(db, user, draft_id)
    if words(d.text) < 20:
        raise HTTPException(422, "Hãy viết ít nhất 20 từ trước khi nhận phản hồi")
    if not ai.enabled_for(user):
        raise HTTPException(409, "AI đang tắt hoặc chưa cấu hình nên chưa nhận xét được bài viết")
    p = db.get(WritingPrompt, d.prompt_id) if d.prompt_id else None
    task_text = "\n".join(filter(None, [d.prompt_text, visual_text(p.visual if p else None)]))
    try:
        if body.kind == "grammar":
            out = ai.check_writing_grammar(db, d.text, task_text)
        else:
            out = ai.rubric_feedback(db, d.text, d.task, task_text, p.min_words if p else 80)
    except ai.AIUnavailable:
        raise HTTPException(
            503, "Chưa nhận xét được lúc này: dịch vụ AI không phản hồi. Bài viết vẫn được lưu, hãy thử lại sau."
        ) from None
    if body.kind == "grammar":
        d.revealed = False  # a new check means new corrections to work on first
        gp_ids = set(db.scalars(select(GrammarPoint.id)))
        for i in out["issues"]:
            if i["certainty"] == "needs_context":
                continue  # 21.3: never counted
            mapped = i.get("rule_id") if i.get("rule_id") in gp_ids else None
            if mapped is None and (g := learning.gp_for_tag(db, i["tag"])):
                mapped = g.id
            sentence = _sentence_of(out["text"], i["span"])
            learning.record_error(
                db,
                user.id,
                attempt=None,
                source_text=sentence,
                corrected_text=sentence.replace(i["span"], i["correction"], 1),
                span=i["span"],
                tag=i["tag"],
                severity=i["severity"],
                certainty=i["certainty"],
                explanation=i["explanation_vi"],
                grammar_point_id=mapped,
                source_type="writing",
                writing_draft_id=d.id,
            )
        learning.record_writing_evidence(db, user.id, {u["rule_id"] for u in out.get("used_well", [])})
    d.feedback = {**(d.feedback or {}), body.kind: out}
    d.checked_at = learning.utcnow()
    db.commit()
    return draft_out(db, d)


@router.post("/drafts/{draft_id}/reveal")
def reveal(draft_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    d = own_draft(db, user, draft_id)
    g = (d.feedback or {}).get("grammar")
    if not g:
        raise HTTPException(409, "Chưa có phản hồi ngữ pháp")
    if normalize(d.text, keep_case=True) == normalize(g.get("text", ""), keep_case=True) and g.get("issues"):
        raise HTTPException(409, "Hãy tự sửa bài trước rồi mới xem gợi ý sửa")
    d.revealed = True
    db.commit()
    return draft_out(db, d)


# ---------- benchmark essays (27): the same unaided task at weeks 0, 4 and 8 ----------

CHECKPOINT_AFTER = timedelta(weeks=4)
MAX_COUNTED = 12  # the grammar check reports at most this many issues


class BenchmarkIn(BaseModel):
    prompt_id: str = Field(max_length=200)
    text: str = Field(max_length=20000)


def _benchmarks(db: Session, user_id) -> list[BenchmarkEssay]:
    q = select(BenchmarkEssay).where(BenchmarkEssay.user_id == user_id).order_by(BenchmarkEssay.written_at)
    return list(db.scalars(q))


@router.get("/benchmarks")
def benchmarks(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = _benchmarks(db, user.id)
    items = []
    for b in rows:
        n = words(b.content)
        items.append(
            {
                "id": str(b.id),
                "written_at": b.written_at,
                "week": (b.written_at - rows[0].written_at).days // 7,
                "words": n,
                "errors": b.errors,
                "capped": b.errors == MAX_COUNTED,
                "per_100_words": round(100 * b.errors / n, 1) if n and b.errors is not None else None,
            }
        )
    used = {b.prompt for b in rows}
    q = select(WritingPrompt).where(WritingPrompt.task == "task2").order_by(WritingPrompt.order)
    fresh = next((p for p in db.scalars(q) if p.text not in used), None)
    next_on = rows[-1].written_at + CHECKPOINT_AFTER if rows else None
    return {
        "items": items,
        "next_on": next_on,
        "due": not next_on or learning.utcnow() >= next_on,
        "prompt": {"id": fresh.id, "text": fresh.text} if fresh else None,
    }


@router.post("/benchmarks", status_code=201)
def add_benchmark(body: BenchmarkIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = db.get(WritingPrompt, body.prompt_id)
    if p is None or p.task != "task2":
        raise HTTPException(422, "Đề không hợp lệ")
    if words(body.text) < 50:
        raise HTTPException(422, "Bài viết mốc cần ít nhất 50 từ")
    b = BenchmarkEssay(user_id=user.id, task_type="task2_checkpoint", prompt=p.text, content=body.text)
    db.add(b)
    db.commit()
    return {"id": str(b.id)}


@router.post("/benchmarks/{essay_id}/count")
def count_benchmark(essay_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Counts errors only: nothing goes to the Error Bank, the essay stays a measurement."""
    b = db.get(BenchmarkEssay, essay_id)
    if b is None or b.user_id != user.id:
        raise HTTPException(404, "Không tìm thấy")
    if not ai.enabled_for(user):
        raise HTTPException(409, "AI đang tắt hoặc chưa cấu hình nên chưa đếm được lỗi")
    try:
        out = ai.check_writing_grammar(db, b.content, b.prompt)
    except ai.AIUnavailable:
        raise HTTPException(503, "Chưa đếm được: dịch vụ AI không phản hồi. Bài vẫn được lưu, hãy thử lại sau.") from None
    b.errors = sum(i["certainty"] == "error" for i in out["issues"])
    db.commit()
    return {"errors": b.errors}


@router.get("/trends")
def trends(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Errors across pieces of writing (MVP 3): per checked draft, and tags that recur in >= 2 drafts."""
    rows = db.scalars(
        select(WritingDraft)
        .where(WritingDraft.user_id == user.id, WritingDraft.checked_at.is_not(None))
        .order_by(WritingDraft.checked_at)
    )
    errs = db.execute(
        select(ErrorRecord.writing_draft_id, ErrorRecord.tag).where(
            ErrorRecord.user_id == user.id, ErrorRecord.source_type == "writing", ErrorRecord.certainty == "error"
        )
    ).all()
    by_draft: dict = {}
    for did, tag in errs:
        by_draft.setdefault(did, Counter())[tag] += 1
    items, drafts_per_tag = [], Counter()
    for d in rows:
        g = (d.feedback or {}).get("grammar")
        if not g:
            continue
        c = by_draft.get(d.id, Counter())
        drafts_per_tag.update(c.keys())
        n = words(g.get("text", ""))
        total = sum(c.values())
        items.append(
            {
                "id": str(d.id),
                "prompt_text": d.prompt_text,
                "checked_at": d.checked_at,
                "words": n,
                "errors": total,
                "per_100_words": round(100 * total / n, 1) if n else None,
                "top_tags": [{"tag": t, "label": ERROR_TAGS[t][1], "n": k} for t, k in c.most_common(3)],
            }
        )
    recurring = [{"tag": t, "label": ERROR_TAGS[t][1], "drafts": k} for t, k in drafts_per_tag.most_common() if k >= 2]
    return {"items": items, "recurring": recurring}
