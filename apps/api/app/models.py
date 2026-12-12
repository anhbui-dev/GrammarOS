"""Data model, PRD sections 11, 21.5, 22. One user for now; user_id kept for later (18.1)."""

import uuid
from datetime import UTC, date, datetime

from sqlalchemy import JSON, Date, DateTime, Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base

Json = JSON().with_variant(JSONB(), "postgresql")


def now() -> datetime:
    return datetime.now(UTC)


def uid() -> Mapped[uuid.UUID]:
    return mapped_column(Uuid, primary_key=True, default=uuid.uuid4)


def ts(**kw) -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), default=now, **kw)


class User(Base):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = uid()
    email: Mapped[str | None] = mapped_column(String, unique=True, index=True)  # stored lower-case
    password_hash: Mapped[str | None] = mapped_column(String)
    # daily_minutes, exam_type, target_band, exam_date, reminder_time, ai_enabled, spelling_variety
    settings: Mapped[dict] = mapped_column(Json, default=dict)
    onboarded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = ts()


class Source(Base):
    __tablename__ = "sources"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    publisher: Mapped[str]
    title: Mapped[str]
    url: Mapped[str]
    variety: Mapped[str] = mapped_column(default="neutral")
    retrieved_at: Mapped[date | None] = mapped_column(Date)
    last_verified_at: Mapped[date | None] = mapped_column(Date)
    license_or_usage_note: Mapped[str] = mapped_column(Text, default="")


class GrammarPoint(Base):
    __tablename__ = "grammar_points"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    title: Mapped[str]
    category: Mapped[str]
    cefr_level: Mapped[str]
    variety: Mapped[str] = mapped_column(default="en-GB")
    order: Mapped[int] = mapped_column(Integer, default=0)
    review_status: Mapped[str] = mapped_column(default="draft")
    content_version: Mapped[int] = mapped_column(default=1)
    last_verified_at: Mapped[date | None] = mapped_column(Date)
    reviewer_note: Mapped[str] = mapped_column(Text, default="")
    quick_rule: Mapped[str] = mapped_column(Text, default="")
    # core_meaning, form, when_to_use, when_not_to_use, contrast (markdown)
    sections: Mapped[dict] = mapped_column(Json, default=dict)
    examples: Mapped[list] = mapped_column(Json, default=list)  # {sentence, why_it_works, context}
    mistakes: Mapped[list] = mapped_column(Json, default=list)  # {incorrect, correct, explanation, cause}
    contrast_pair: Mapped[dict] = mapped_column(Json, default=dict)  # {a, b, question}
    source_ids: Mapped[list] = mapped_column(Json, default=list)
    # Doubles as the ErrorTag <-> GrammarPoint many-to-many map (21.2)
    error_tags: Mapped[list] = mapped_column(Json, default=list)


class Exercise(Base):
    __tablename__ = "exercises"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    grammar_point_id: Mapped[str] = mapped_column(ForeignKey("grammar_points.id"), index=True)
    # mcq | gap_fill | error_correction | transformation | production | concept
    type: Mapped[str]
    phase: Mapped[str] = mapped_column(default="practice")  # diagnostic | practice
    facet: Mapped[str] = mapped_column(default="recognition")  # recognition | retrieval | production | concept
    prompt: Mapped[str] = mapped_column(Text)
    sentence: Mapped[str | None] = mapped_column(Text)  # text to correct/transform
    options: Mapped[list] = mapped_column(Json, default=list)
    # answer, accepted_answers, required_pattern, explanation, error_tag, target
    key: Mapped[dict] = mapped_column(Json, default=dict)
    hints: Mapped[list] = mapped_column(Json, default=list)  # [context, rule, model]
    difficulty: Mapped[int] = mapped_column(default=1)


class AcceptedAnswerCandidate(Base):
    __tablename__ = "accepted_answer_candidates"
    id: Mapped[uuid.UUID] = uid()
    exercise_id: Mapped[str] = mapped_column(ForeignKey("exercises.id"))
    text: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(default="pending")  # pending | accepted | rejected
    created_at: Mapped[datetime] = ts()


class Attempt(Base):
    __tablename__ = "attempts"
    id: Mapped[uuid.UUID] = uid()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    # null for error-bank rewrites, which have no stored exercise
    exercise_id: Mapped[str | None] = mapped_column(ForeignKey("exercises.id"), index=True)
    error_record_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("error_records.id", ondelete="SET NULL"))
    response: Mapped[str] = mapped_column(Text)
    result: Mapped[str]  # correct | correct_alt | incorrect | unclear
    grading_tier: Mapped[str]  # T1 | T2 | T3 | self
    latency_ms: Mapped[int | None]
    hint_level: Mapped[int] = mapped_column(default=0)
    try_no: Mapped[int] = mapped_column(default=1)
    context: Mapped[str] = mapped_column(default="practice")  # lesson | lab | review | placement
    feedback: Mapped[dict] = mapped_column(Json, default=dict)
    created_at: Mapped[datetime] = ts(index=True)


class ErrorRecord(Base):
    __tablename__ = "error_records"
    id: Mapped[uuid.UUID] = uid()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    attempt_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("attempts.id", ondelete="SET NULL", use_alter=True))
    source_text: Mapped[str] = mapped_column(Text)
    corrected_text: Mapped[str] = mapped_column(Text)
    span: Mapped[str] = mapped_column(Text, default="")
    tag: Mapped[str] = mapped_column(index=True)
    severity: Mapped[str] = mapped_column(default="S2")
    certainty: Mapped[str] = mapped_column(default="error")
    explanation: Mapped[str] = mapped_column(Text, default="")
    grammar_point_id: Mapped[str | None] = mapped_column(ForeignKey("grammar_points.id"))
    source_type: Mapped[str] = mapped_column(default="exercise")  # exercise | writing | speaking
    writing_draft_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("writing_drafts.id", ondelete="SET NULL"), index=True
    )
    status: Mapped[str] = mapped_column(default="new")  # new | fixing | stable
    rewrite_sentence: Mapped[str | None] = mapped_column(Text)
    first_seen_at: Mapped[datetime] = ts()
    last_seen_at: Mapped[datetime] = ts()


class ReviewItem(Base):
    __tablename__ = "review_items"
    id: Mapped[uuid.UUID] = uid()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    item_type: Mapped[str]  # concept | skill | error | idea | collocation (the last two: Knowledge Base quiz)
    ref_id: Mapped[str | None] = mapped_column(String, index=True)  # idea cluster / collocation id
    grammar_point_id: Mapped[str | None] = mapped_column(ForeignKey("grammar_points.id"))
    facet: Mapped[str | None]  # recognition | production (skill items)
    error_record_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("error_records.id", ondelete="CASCADE"))
    fsrs_state: Mapped[dict] = mapped_column(Json)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    created_at: Mapped[datetime] = ts()


class ReviewLog(Base):
    __tablename__ = "review_logs"
    id: Mapped[uuid.UUID] = uid()
    item_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("review_items.id", ondelete="CASCADE"), index=True)
    attempt_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("attempts.id", ondelete="SET NULL"))
    rating: Mapped[int]
    state_before: Mapped[dict] = mapped_column(Json)
    state_after: Mapped[dict] = mapped_column(Json)
    elapsed_days: Mapped[float] = mapped_column(Float, default=0)
    elapsed_ms: Mapped[int | None]
    hint_level: Mapped[int] = mapped_column(default=0)
    grading_tier: Mapped[str | None]
    reviewed_at: Mapped[datetime] = ts()


class Mastery(Base):
    __tablename__ = "mastery"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    grammar_point_id: Mapped[str] = mapped_column(ForeignKey("grammar_points.id"), primary_key=True)
    state: Mapped[str] = mapped_column(default="not_started")
    # set when a Writing Studio check found the structure used correctly in real writing (22.4 'mastered')
    writing_evidence_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = ts(onupdate=now)


class AiCallLog(Base):
    __tablename__ = "ai_call_logs"
    id: Mapped[uuid.UUID] = uid()
    task: Mapped[str]
    model: Mapped[str]
    tokens_in: Mapped[int] = mapped_column(default=0)
    tokens_out: Mapped[int] = mapped_column(default=0)
    latency_ms: Mapped[int] = mapped_column(default=0)
    validation_result: Mapped[str]  # ok | invalid:<reason> | error:<type>
    cost_estimate: Mapped[float] = mapped_column(Float, default=0)
    created_at: Mapped[datetime] = ts(index=True)


class ChatGPTAuth(Base):
    """OAuth tokens of the owner's ChatGPT account (chatgpt_web.py). One row, id=1: the whole server shares it."""

    __tablename__ = "chatgpt_auth"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    access_token: Mapped[str] = mapped_column(Text)
    refresh_token: Mapped[str | None] = mapped_column(Text)
    id_token: Mapped[str | None] = mapped_column(Text)
    account_id: Mapped[str] = mapped_column(String)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = ts(onupdate=now)


class AiCache(Base):
    __tablename__ = "ai_cache"
    key: Mapped[str] = mapped_column(String, primary_key=True)
    value: Mapped[dict] = mapped_column(Json)
    created_at: Mapped[datetime] = ts()


class Report(Base):
    """'Report content issue' (19.6) and 'Phản hồi này sai' gold-set candidates (23.7)."""

    __tablename__ = "reports"
    id: Mapped[uuid.UUID] = uid()
    kind: Mapped[str]  # content_issue | ai_wrong
    ref_id: Mapped[str]  # grammar point / exercise / attempt id
    note: Mapped[str] = mapped_column(Text, default="")
    payload: Mapped[dict] = mapped_column(Json, default=dict)
    status: Mapped[str] = mapped_column(default="open")
    created_at: Mapped[datetime] = ts()


class BenchmarkEssay(Base):
    __tablename__ = "benchmark_essays"
    id: Mapped[uuid.UUID] = uid()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    task_type: Mapped[str]
    prompt: Mapped[str] = mapped_column(Text)
    content: Mapped[str] = mapped_column(Text)
    written_at: Mapped[datetime] = ts()
    external_rating_notes: Mapped[str] = mapped_column(Text, default="")
    errors: Mapped[int | None] = mapped_column(Integer)  # certain grammar errors the AI counted; None = not counted


class ContentChangeLog(Base):
    __tablename__ = "content_change_log"
    id: Mapped[uuid.UUID] = uid()
    content_id: Mapped[str]
    from_version: Mapped[int | None]
    to_version: Mapped[int]
    note: Mapped[str] = mapped_column(Text, default="")
    changed_at: Mapped[datetime] = ts()


# ---------- Knowledge Base (MVP 2, PRD 3C, 6) ----------


class Topic(Base):
    __tablename__ = "topics"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    title: Mapped[str]
    title_vi: Mapped[str] = mapped_column(default="")
    order: Mapped[int] = mapped_column(Integer, default=0)
    review_status: Mapped[str] = mapped_column(default="draft")
    content_version: Mapped[int] = mapped_column(default=1)
    last_verified_at: Mapped[date | None] = mapped_column(Date)
    reviewer_note: Mapped[str] = mapped_column(Text, default="")
    core_concepts: Mapped[list] = mapped_column(Json, default=list)  # {term, meaning_vi}
    source_ids: Mapped[list] = mapped_column(Json, default=list)


class IdeaCluster(Base):
    """claim -> explanation -> mechanism -> consequence -> example -> limitation/counterargument (Decision 4)."""

    __tablename__ = "idea_clusters"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    topic_id: Mapped[str] = mapped_column(ForeignKey("topics.id"), index=True)
    order: Mapped[int] = mapped_column(Integer, default=0)
    # claim, explanation, mechanism, consequence, example, limitation, counterargument, planning_frame,
    # collocations [{id, phrase, meaning_vi, pattern, example}], sentence_patterns [{id, function, pattern, example}],
    # questions, confidence
    data: Mapped[dict] = mapped_column(Json, default=dict)
    essay_types: Mapped[list] = mapped_column(Json, default=list)
    grammar_ids: Mapped[list] = mapped_column(Json, default=list)
    search_text: Mapped[str] = mapped_column(Text, default="")  # lower-cased text of every field, for search


class Favorite(Base):
    __tablename__ = "favorites"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    ref_id: Mapped[str] = mapped_column(String, primary_key=True)  # cluster, collocation or pattern id
    kind: Mapped[str]  # idea | collocation | pattern
    created_at: Mapped[datetime] = ts()


# ---------- Writing Studio (MVP 3, PRD 3D, 24) ----------


class WritingPrompt(Base):
    __tablename__ = "writing_prompts"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    task: Mapped[str]  # task1 | task2
    exam: Mapped[str] = mapped_column(default="both")  # academic | general | both
    kind: Mapped[str]  # task2: essay type; task1: line | bar | table | process | map | letter
    topic_id: Mapped[str | None] = mapped_column(ForeignKey("topics.id"))
    text: Mapped[str] = mapped_column(Text)
    visual: Mapped[dict | None] = mapped_column(Json)  # Task 1 chart/table/process data, drawn by the web app
    min_words: Mapped[int] = mapped_column(default=250)
    order: Mapped[int] = mapped_column(Integer, default=0)


class WritingGuide(Base):
    """Method and tips for one task or task kind (content/writing/guides.yaml)."""

    __tablename__ = "writing_guides"
    id: Mapped[str] = mapped_column(String, primary_key=True)  # task1 | task2 | letter | a kind
    data: Mapped[dict] = mapped_column(Json)
    order: Mapped[int] = mapped_column(Integer, default=0)


class RubricCriterion(Base):
    """Own paraphrase of the public IELTS writing criteria; the context the rubric feedback is grounded in."""

    __tablename__ = "rubric_criteria"
    id: Mapped[str] = mapped_column(String, primary_key=True)  # TA | TR | CC | LR | GRA
    tasks: Mapped[list] = mapped_column(Json, default=list)
    name: Mapped[str]
    name_vi: Mapped[str] = mapped_column(default="")
    description: Mapped[str] = mapped_column(Text)


class WritingDraft(Base):
    __tablename__ = "writing_drafts"
    id: Mapped[uuid.UUID] = uid()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    prompt_id: Mapped[str | None] = mapped_column(ForeignKey("writing_prompts.id"))
    cluster_id: Mapped[str | None] = mapped_column(ForeignKey("idea_clusters.id"))
    mode: Mapped[str]  # essay | paragraph
    task: Mapped[str] = mapped_column(default="task2")
    prompt_text: Mapped[str] = mapped_column(Text)  # snapshot, so content edits never change old work
    analysis: Mapped[dict] = mapped_column(Json, default=dict)  # topic, instruction, scope
    ideas: Mapped[list] = mapped_column(Json, default=list)  # learner's own ideas, strings
    hint_level: Mapped[int] = mapped_column(default=0)  # brainstorm help used: 1 AI questions, 2 KB ideas
    hints: Mapped[dict] = mapped_column(Json, default=dict)
    stance: Mapped[str] = mapped_column(Text, default="")
    # [{topic_sentence, explanation, mechanism, example, link_back}]
    plan: Mapped[list] = mapped_column(Json, default=list)
    text: Mapped[str] = mapped_column(Text, default="")
    feedback: Mapped[dict] = mapped_column(Json, default=dict)  # {grammar: {...}, rubric: {...}}
    revealed: Mapped[bool] = mapped_column(default=False)  # corrections shown only after a self-revision
    checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = ts()
    updated_at: Mapped[datetime] = ts(onupdate=now)


# ---------- Vocab bank: the learner's own words and chunks ----------


class VocabChunk(Base):
    __tablename__ = "vocab_chunks"
    id: Mapped[uuid.UUID] = uid()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    source_text: Mapped[str] = mapped_column(Text)  # what the learner typed
    chunk: Mapped[str] = mapped_column(Text)  # = source_text when it already was a chunk
    converted: Mapped[bool] = mapped_column(default=False)  # a single word turned into a chunk by AI
    pos: Mapped[str] = mapped_column(default="")  # e.g. verb phrase
    meaning_vi: Mapped[str] = mapped_column(Text, default="")
    example: Mapped[str] = mapped_column(Text, default="")
    topic_id: Mapped[str | None] = mapped_column(ForeignKey("topics.id"))  # null: no matching topic
    my_sentence: Mapped[str | None] = mapped_column(Text)  # last sentence the learner wrote with it correctly
    created_at: Mapped[datetime] = ts()


class StageTest(Base):
    """End-of-stage test: questions from this stage's lessons plus earlier stages, unlabeled; scored on first tries."""

    __tablename__ = "stage_tests"
    id: Mapped[uuid.UUID] = uid()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    stage_id: Mapped[str]
    exercise_ids: Mapped[list] = mapped_column(Json, default=list)
    started_at: Mapped[datetime] = ts()
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    score: Mapped[int | None]
    total: Mapped[int] = mapped_column(default=0)
    detail: Mapped[list] = mapped_column(Json, default=list)  # [{grammar_point_id, title, correct, total}]
