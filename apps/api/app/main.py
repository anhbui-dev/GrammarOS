"""HTTP API, prefix /api/v1, errors as application/problem+json (PRD 11)."""

import csv
import html
import io
import json
import random
import secrets
import statistics
import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Literal

import httpx
from fastapi import APIRouter, BackgroundTasks, Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import Integer, cast, delete, func, select
from sqlalchemy.orm import Session

from . import ai, chatgpt_web, content_ops, knowledge, learning, remind, vocab, writing
from .auth import (
    COOKIE,
    DEFAULT_SETTINGS,
    EMAIL_RE,
    check_password,
    current_user,
    find_user,
    hash_password,
    is_admin,
    login_throttle,
    normalize_email,
    require_admin,
    session_epoch,
    set_session,
)
from .config import settings
from .db import SessionLocal, get_db
from .grading import grade_t1, grade_t2, suggested_rating
from .models import (
    AcceptedAnswerCandidate,
    AiCallLog,
    Attempt,
    BenchmarkEssay,
    ErrorRecord,
    Exercise,
    Favorite,
    GrammarPoint,
    IdeaCluster,
    Mastery,
    Report,
    ReviewItem,
    ReviewLog,
    Source,
    StageTest,
    Topic,
    User,
    VocabChunk,
    WritingDraft,
)
from .taxonomy import ERROR_TAGS

app = FastAPI(title="GrammarOS API", version="0.1.0")
api = APIRouter(prefix="/api/v1")
authed = APIRouter(prefix="/api/v1", dependencies=[Depends(current_user)])
admin = APIRouter(prefix="/api/v1/admin", dependencies=[Depends(require_admin)])


# ---------- problem+json, origin check ----------


def problem(status: int, title: str, detail=None) -> JSONResponse:
    return JSONResponse(
        {"type": "about:blank", "title": title, "status": status, "detail": detail},
        status_code=status,
        media_type="application/problem+json",
    )


@app.exception_handler(HTTPException)
async def _http_exc(_: Request, exc: HTTPException):
    return problem(exc.status_code, str(exc.detail))


@app.exception_handler(RequestValidationError)
async def _validation_exc(_: Request, exc: RequestValidationError):
    return problem(422, "Dữ liệu gửi lên không hợp lệ", exc.errors())


@app.middleware("http")
async def origin_check(request: Request, call_next):
    """Write requests from a browser must come from our own web origin (CSRF guard)."""
    origin = request.headers.get("origin")
    if request.method not in ("GET", "HEAD", "OPTIONS") and origin and origin != settings.web_origin:
        return problem(403, "Origin không hợp lệ")
    return await call_next(request)


# ---------- helpers ----------

VISIBLE = learning.VISIBLE
gp_for_tag = learning.gp_for_tag


ai_on = ai.enabled_for


def public_exercise(e: Exercise, labeled: bool = False, gp: GrammarPoint | None = None) -> dict:
    out = {
        "id": e.id,
        "type": e.type,
        "phase": e.phase,
        "prompt": e.prompt,
        "sentence": e.sentence,
        "options": e.options,
        "hint_count": len(e.hints),
        "ai": e.phase == "generated",
    }
    if labeled and gp:
        out["grammar_point"] = {"id": gp.id, "title": gp.title}
    return out


def days_text(due: datetime) -> str:
    d = (due - datetime.now(UTC)).total_seconds() / 86400
    if d < 1 / 24:
        return "trong phiên này"
    if d < 1:
        return f"{max(1, round(d * 24))} giờ"
    return f"{round(d)} ngày"


def get_gp(db: Session, gp_id: str) -> GrammarPoint:
    gp = db.get(GrammarPoint, gp_id)
    if gp is None or gp.review_status not in VISIBLE:
        raise HTTPException(404, "Không tìm thấy bài học")
    return gp


# ---------- auth ----------


class LoginIn(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=200)


class RegisterIn(LoginIn):
    password: str = Field(min_length=8, max_length=200)


def _client_key(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@api.get("/auth/config")
def auth_config():
    return {"registration_open": settings.registration_open}


@api.post("/auth/register", status_code=201)
def register(body: RegisterIn, response: Response, db: Session = Depends(get_db)):
    if not settings.registration_open:
        raise HTTPException(403, "Đăng ký tài khoản mới đang tắt")
    email = normalize_email(body.email)
    if not EMAIL_RE.match(email):
        raise HTTPException(422, "Email không hợp lệ")
    if find_user(db, email):
        raise HTTPException(409, "Email này đã có tài khoản. Hãy đăng nhập.")
    user = User(email=email, password_hash=hash_password(body.password), settings=dict(DEFAULT_SETTINGS))
    db.add(user)
    db.commit()
    set_session(response, user)
    return {"ok": True}


@api.post("/auth/login")
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    key = _client_key(request)
    if login_throttle.blocked(key):
        raise HTTPException(429, "Đăng nhập sai quá nhiều lần. Thử lại sau 15 phút.")
    user = find_user(db, body.email)
    if not check_password(user, body.password):
        login_throttle.fail(key)
        raise HTTPException(401, "Email hoặc mật khẩu không đúng")
    login_throttle.reset(key)
    set_session(response, user)
    return {"ok": True}


class PasswordIn(BaseModel):
    current: str = Field(max_length=200)
    new: str = Field(min_length=8, max_length=200)


@api.post("/auth/password")
def change_password(
    body: PasswordIn, request: Request, response: Response, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    key = _client_key(request)
    if login_throttle.blocked(key):
        raise HTTPException(429, "Nhập sai quá nhiều lần. Thử lại sau 15 phút.")
    if not check_password(user, body.current):
        login_throttle.fail(key)
        raise HTTPException(422, "Mật khẩu hiện tại không đúng")  # not 401: the session itself is fine
    user.password_hash = hash_password(body.new)
    user.settings = {**user.settings, "session_epoch": session_epoch(user) + 1}
    db.commit()
    set_session(response, user)
    return {"ok": True}


@api.post("/auth/logout")
def logout(response: Response):
    response.delete_cookie(COOKIE)
    return {"ok": True}


@api.api_route("/health", methods=["GET", "HEAD"])  # uptime monitors often probe with HEAD
def health():
    return {"ok": True}


# ---------- me, settings, onboarding ----------


class SettingsIn(BaseModel):
    daily_minutes: Literal[15, 30, 60] | None = None
    ai_enabled: bool | None = None
    reminder_time: str | None = Field(None, pattern=r"^\d{2}:\d{2}$")
    spelling_variety: Literal["en-GB", "en-US"] | None = None
    exam_type: Literal["academic", "general"] | None = None
    target_band: float | None = Field(None, ge=4, le=9)
    exam_date: date | None = None
    telegram_chat_id: str | None = Field(None, pattern=r"^(-?\d{3,20})?$")  # empty turns reminders off


def ai_usage(db: Session) -> dict:
    c = ai.LLMClient(db)
    day = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    return {"configured": c.configured, "calls_today": c.calls_since(day)}


@authed.get("/me")
def me(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {
        "email": user.email,
        "is_admin": is_admin(db, user),
        "settings": user.settings,
        "onboarded": user.onboarded_at is not None,
        "ai": ai_usage(db),
        "telegram_ready": bool(settings.telegram_bot_token),
    }


@authed.put("/settings")
def put_settings(body: SettingsIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    user.settings = {**user.settings, **body.model_dump(exclude_none=True, mode="json")}
    db.commit()
    return {"settings": user.settings}


@authed.get("/onboarding/placement")
def placement(db: Session = Depends(get_db)):
    """25.1: 20-25 unlabeled diagnostic items, interleaved across grammar points."""
    by_gp: dict[str, list[Exercise]] = {}
    q = (
        select(Exercise)
        .join(GrammarPoint)
        .where(Exercise.phase == "diagnostic", GrammarPoint.review_status.in_(VISIBLE))
        .order_by(GrammarPoint.order, Exercise.id)
    )
    for e in db.scalars(q):
        by_gp.setdefault(e.grammar_point_id, []).append(e)
    out = []
    while any(by_gp.values()) and len(out) < 25:
        for lst in by_gp.values():
            if lst:
                out.append(public_exercise(lst.pop(0)))
    return {"items": out}


class OnboardingIn(SettingsIn):
    baseline_prompt: str = Field(max_length=2000)
    baseline_text: str = Field(default="", max_length=20000)


@authed.post("/onboarding")
def finish_onboarding(body: OnboardingIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    data = body.model_dump(exclude_none=True, mode="json")
    prompt, text = data.pop("baseline_prompt"), data.pop("baseline_text", "")
    user.settings = {**user.settings, **data}
    if text.strip():
        db.add(BenchmarkEssay(user_id=user.id, task_type="task2_baseline", prompt=prompt, content=text))
    user.onboarded_at = datetime.now(UTC)
    db.commit()
    return {"ok": True}


# ---------- grammar ----------


@authed.get("/grammar")
def list_grammar(user: User = Depends(current_user), db: Session = Depends(get_db)):
    states = {m.grammar_point_id: m.state for m in db.scalars(select(Mastery).where(Mastery.user_id == user.id))}
    gps = db.scalars(select(GrammarPoint).where(GrammarPoint.review_status.in_(VISIBLE)).order_by(GrammarPoint.order))
    return {
        "items": [
            {
                "id": g.id,
                "title": g.title,
                "category": g.category,
                "cefr_level": g.cefr_level,
                "review_status": g.review_status,
                "state": states.get(g.id, "not_started"),
            }
            for g in gps
        ]
    }


def _lesson_parts_done(db: Session, user_id, states: dict[str, str]) -> dict[str, int]:
    """How many of the 4 lesson parts (quick check, lesson, practice, own sentences) the learner has finished."""
    tried = set(db.scalars(select(Attempt.exercise_id).where(Attempt.user_id == user_id, Attempt.exercise_id.is_not(None))))
    groups: dict[str, dict[str, list[str]]] = {}
    for e in db.scalars(select(Exercise).where(Exercise.type != "concept", Exercise.phase.in_(["diagnostic", "practice"]))):
        part = "diagnostic" if e.phase == "diagnostic" else "production" if e.type == "production" else "practice"
        groups.setdefault(e.grammar_point_id, {}).setdefault(part, []).append(e.id)
    out = {}
    for gp_id, g in groups.items():
        st = states.get(gp_id, "not_started")
        read = st == "lapsed" or learning.ORDER.index(st) >= learning.ORDER.index("learning")
        done = [bool(g.get(k)) and all(x in tried for x in g[k]) for k in ("diagnostic", "practice", "production")]
        out[gp_id] = int(read) + sum(done)
    return out


@authed.get("/grammar/roadmap")
def grammar_roadmap(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The whole learning path, with lessons that are still being written marked as planned."""
    states = {m.grammar_point_id: m.state for m in db.scalars(select(Mastery).where(Mastery.user_id == user.id))}
    ready = {g.id: g for g in db.scalars(select(GrammarPoint).where(GrammarPoint.review_status.in_(VISIBLE)))}
    parts = _lesson_parts_done(db, user.id, states)
    stages = []
    for st in content_ops.load_roadmap():
        items = [
            {
                **it,
                "available": it["id"] in ready,
                "cefr_level": ready[it["id"]].cefr_level if it["id"] in ready else None,
                "state": states.get(it["id"], "not_started") if it["id"] in ready else "planned",
                "parts_done": parts.get(it["id"], 0),
            }
            for it in st.get("items", [])
        ]
        stages.append({**st, "items": items, "test": _stage_test_status(db, user.id, st["id"], items)})
    return {"stages": stages}


# ---------- end-of-stage test: this stage's lessons plus earlier stages, unlabeled ----------

STAGE_TEST_SIZE = 20
STAGE_TEST_EARLIER = 8  # questions from earlier stages, so old grammar keeps coming back
STAGE_TEST_PASS = 0.8


def _stage_unlocked(items: list[dict]) -> bool:
    return bool(items) and all(it["available"] and it["parts_done"] >= 4 for it in items)


def _stage_test_status(db: Session, user_id, stage_id: str, items: list[dict]) -> dict:
    done = db.scalars(
        select(StageTest).where(
            StageTest.user_id == user_id, StageTest.stage_id == stage_id, StageTest.finished_at.is_not(None)
        )
    ).all()
    best = max(done, key=lambda t: (t.score or 0) / max(t.total, 1), default=None)
    return {
        "unlocked": _stage_unlocked(items),
        "best": {"score": best.score, "total": best.total} if best else None,
        "passed": bool(best and best.total and best.score / best.total >= STAGE_TEST_PASS),
    }


def _spread(db: Session, gp_ids: list[str], n: int) -> list[Exercise]:
    """n auto-graded questions spread evenly over the given lessons, in random order."""
    pools = {}
    for e in db.scalars(
        select(Exercise).where(
            Exercise.grammar_point_id.in_(gp_ids),
            Exercise.phase.in_(["diagnostic", "practice"]),
            Exercise.type.notin_(["production", "concept"]),
        )
    ):
        pools.setdefault(e.grammar_point_id, []).append(e)
    for p in pools.values():
        random.shuffle(p)
    order = list(pools)
    random.shuffle(order)
    out: list[Exercise] = []
    while len(out) < n and any(pools.values()):
        for g in order:
            if pools[g] and len(out) < n:
                out.append(pools[g].pop())
    return out


@authed.post("/grammar/stages/{stage_id}/test")
def start_stage_test(stage_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    stages = grammar_roadmap(user, db)["stages"]
    idx = next((i for i, st in enumerate(stages) if st["id"] == stage_id), None)
    if idx is None:
        raise HTTPException(404, "Không có chặng này")
    if not stages[idx]["test"]["unlocked"]:
        raise HTTPException(409, "Học xong 4/4 phần của mọi bài trong chặng để mở bài test.")
    current = [it["id"] for it in stages[idx]["items"]]
    earlier = [it["id"] for st in stages[:idx] for it in st["items"] if it["available"]]
    n_earlier = STAGE_TEST_EARLIER if earlier else 0
    picked = _spread(db, current, STAGE_TEST_SIZE - n_earlier) + _spread(db, earlier, n_earlier)
    random.shuffle(picked)
    t = StageTest(user_id=user.id, stage_id=stage_id, exercise_ids=[e.id for e in picked], total=len(picked))
    db.add(t)
    db.commit()
    return {
        "test_id": str(t.id),
        "stage": {"id": stage_id, "title_vi": stages[idx]["title_vi"]},
        "earlier": n_earlier,
        "items": [public_exercise(e) for e in picked],
    }


@authed.post("/grammar/stage-tests/{test_id}/finish")
def finish_stage_test(test_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Scored on the server from the learner's first try at each question, so only real answers count."""
    t = db.get(StageTest, test_id)
    if t is None or t.user_id != user.id:
        raise HTTPException(404, "Không tìm thấy bài test")
    if t.finished_at is None:
        first: dict[str, Attempt] = {}
        for a in db.scalars(
            select(Attempt)
            .where(
                Attempt.user_id == user.id,
                Attempt.exercise_id.in_(t.exercise_ids),
                Attempt.context == "stage_test",
                Attempt.created_at >= t.started_at,
            )
            .order_by(Attempt.created_at)
        ):
            first.setdefault(a.exercise_id, a)
        exs = {e.id: e for e in db.scalars(select(Exercise).where(Exercise.id.in_(t.exercise_ids)))}
        titles = dict(db.execute(select(GrammarPoint.id, GrammarPoint.title)).all())
        per: dict[str, dict] = {}
        for ex_id in t.exercise_ids:
            gp_id = exs[ex_id].grammar_point_id if ex_id in exs else None
            row = per.setdefault(
                gp_id, {"grammar_point_id": gp_id, "title": titles.get(gp_id, ""), "correct": 0, "total": 0}
            )
            a = first.get(ex_id)
            row["total"] += 1
            row["correct"] += int(bool(a) and a.result in ("correct", "correct_alt") and a.hint_level == 0)
        t.detail = sorted(per.values(), key=lambda r: r["correct"] / r["total"])
        t.score = sum(r["correct"] for r in per.values())
        t.finished_at = datetime.now(UTC)
        db.commit()
    return {
        "score": t.score,
        "total": t.total,
        "passed": bool(t.total) and t.score / t.total >= STAGE_TEST_PASS,
        "pass_mark": STAGE_TEST_PASS,
        "detail": t.detail,
    }


@authed.get("/grammar/{gp_id}")
def get_lesson(gp_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    gp = get_gp(db, gp_id)
    sources = db.scalars(select(Source).where(Source.id.in_(gp.source_ids))).all()
    exs = db.scalars(
        select(Exercise)
        .where(
            Exercise.grammar_point_id == gp.id, Exercise.phase.in_(["diagnostic", "practice"]), Exercise.type != "concept"
        )
        .order_by(Exercise.id)
    ).all()
    # recognition before recall before free correction (easy to hard)
    rank = {"mcq": 0, "gap_fill": 1, "transformation": 2, "error_correction": 3, "production": 4}
    exs = sorted(exs, key=lambda e: (rank.get(e.type, 9), e.id))
    m = db.get(Mastery, (user.id, gp.id))
    return {
        "last_attempts": _last_lesson_attempts(db, user.id, [e.id for e in exs]),
        "id": gp.id,
        "title": gp.title,
        "category": gp.category,
        "cefr_level": gp.cefr_level,
        "review_status": gp.review_status,
        "content_version": gp.content_version,
        "last_verified_at": gp.last_verified_at,
        "quick_rule": gp.quick_rule,
        "sections": gp.sections,
        "examples": gp.examples,
        "mistakes": gp.mistakes,
        "contrast_pair": gp.contrast_pair,
        "error_tags": gp.error_tags,
        "state": m.state if m else "not_started",
        "sources": [
            {
                "id": s.id,
                "publisher": s.publisher,
                "title": s.title,
                "url": s.url,
                "variety": s.variety,
                "retrieved_at": s.retrieved_at,
                "last_verified_at": s.last_verified_at,
            }
            for s in sources
        ],
        "diagnostic": [public_exercise(e) for e in exs if e.phase == "diagnostic"],
        "practice": [public_exercise(e) for e in exs if e.phase == "practice" and e.type != "production"],
        "production": [public_exercise(e) for e in exs if e.type == "production"],
    }


def _last_lesson_attempts(db: Session, user_id, ex_ids: list[str]) -> dict:
    """The learner's latest lesson attempt per exercise, so a lesson resumes where they left it."""
    rows = db.scalars(
        select(Attempt)
        .where(Attempt.user_id == user_id, Attempt.exercise_id.in_(ex_ids), Attempt.context == "lesson")
        .order_by(Attempt.created_at)
    ).all()
    return {
        a.exercise_id: {
            "response": a.response,
            "attempt_id": str(a.id),
            "result": a.result,
            "feedback": a.feedback,
            "max_rating": learning_cap(a.result, a.hint_level),
        }
        for a in rows  # later rows overwrite earlier ones
    }


@authed.post("/grammar/{gp_id}/complete")
def complete_lesson(gp_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    get_gp(db, gp_id)
    state = learning.advance(db, user.id, gp_id, "lesson_done")
    learning.ensure_items_for_point(db, user.id, gp_id)
    db.commit()
    return {"state": state}


# ---------- exercises ----------


class HintIn(BaseModel):
    level: int = Field(ge=1, le=3)


@authed.post("/exercises/{ex_id}/hint")
def hint(ex_id: str, body: HintIn, db: Session = Depends(get_db)):
    ex = db.get(Exercise, ex_id)
    if ex is None:
        raise HTTPException(404, "Không tìm thấy bài")
    if body.level > len(ex.hints):
        raise HTTPException(404, "Bài này không có gợi ý ở mức này")
    return {"level": body.level, "text": ex.hints[body.level - 1]}


class AttemptIn(BaseModel):
    response: str = Field(min_length=1, max_length=2000)
    latency_ms: int | None = Field(None, ge=0)
    hint_level: int = Field(0, ge=0, le=3)
    try_no: int = Field(1, ge=1)
    context: Literal["lesson", "lab", "review", "placement", "stage_test"] = "lesson"


def _ai_grade(db, user, ex_prompt: str, response: str, gp: GrammarPoint | None) -> tuple[str, dict]:
    """T3 or T2 fallback. Returns (result, feedback). AI failure degrades to 'unclear' (23.1)."""
    if gp is None:
        return "unclear", {"message": "Không có bài học liên quan để đối chiếu. Hãy tự đánh giá câu."}
    if not ai_on(user):
        return "unclear", {"message": "AI đang tắt. Xem đáp án mẫu và tự đánh giá câu."}
    try:
        ev = ai.evaluate_sentence(db, response, ex_prompt, gp, learning.example_band(db, user.id))
    except ai.AIUnavailable:
        msg = (
            "Chưa kiểm tra được câu này. Kết nối tới dịch vụ AI bị gián đoạn. "
            "Bạn có thể thử lại hoặc bỏ qua, câu vẫn được lưu."
        )
        return "unclear", {"message": msg, "ai_failed": True}
    has_error = any(i["certainty"] == "error" for i in ev["issues"])
    if has_error:
        result = "incorrect"
    elif ev["verdict"] == "needs_context" or not ev["target_used"]:
        result = "unclear"
    else:
        result = "correct" if ev["verdict"] == "correct" else "correct_alt"
    srcs = db.scalars(select(Source).where(Source.id.in_(gp.source_ids))).all()
    ev["sources"] = [{"id": s.id, "title": s.title, "url": s.url} for s in srcs]
    ev["ai_generated"] = True
    return result, ev


def _record_ai_errors(db, user, attempt: Attempt, sentence: str, ev: dict, gp_id: str | None) -> list[str]:
    ids = []
    for i in ev.get("issues", []):
        if i["certainty"] == "needs_context":
            continue  # 21.3: never counted
        corrected = sentence.replace(i["span"], i["correction"], 1)
        mapped = i.get("rule_id") if i.get("rule_id") and db.get(GrammarPoint, i["rule_id"]) else None
        if mapped is None and (g := gp_for_tag(db, i["tag"])):
            mapped = g.id
        rec = learning.record_error(
            db,
            user.id,
            attempt=attempt,
            source_text=sentence,
            corrected_text=corrected,
            span=i["span"],
            tag=i["tag"],
            severity=i["severity"],
            certainty=i["certainty"],
            explanation=i["explanation_vi"],
            grammar_point_id=mapped or gp_id,
        )
        ids.append(str(rec.id))
    return ids


def top_up_production(user_id, gp_id: str) -> None:
    """Runs after the response: once every situation of a point has been used, write one more, so reviews stay fresh."""
    with SessionLocal() as db:
        gp = db.get(GrammarPoint, gp_id)
        mine = select(Exercise).where(
            Exercise.grammar_point_id == gp_id, Exercise.type == "production", Exercise.phase.in_(["practice", "generated"])
        )
        tried = select(Attempt.exercise_id).where(Attempt.user_id == user_id, Attempt.exercise_id.is_not(None))
        if db.scalars(mine.where(Exercise.id.not_in(tried))).first():
            return
        try:
            prompts = [e.prompt for e in db.scalars(mine)]
            out = ai.make_production_prompt(db, gp, prompts, learning.example_band(db, user_id))
        except ai.AIUnavailable:
            return  # the authored situations simply repeat
        db.add(
            Exercise(
                id=f"{gp_id}:ai_{secrets.token_hex(5)}",
                grammar_point_id=gp_id,
                type="production",
                phase="generated",
                facet="production",
                prompt=out["prompt_vi"],
                key={"model_answer": out["model_answer"]},
                hints=content_ops._hints({"type": "production", **out}, {"quick_rule": gp.quick_rule}),
            )
        )
        db.commit()


@authed.post("/exercises/{ex_id}/attempts")
def submit_attempt(
    ex_id: str,
    body: AttemptIn,
    background: BackgroundTasks,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    ex = db.get(Exercise, ex_id)
    if ex is None:
        raise HTTPException(404, "Không tìm thấy bài")
    gp = db.get(GrammarPoint, ex.grammar_point_id)
    feedback: dict = {}
    if ex.type in ("mcq", "gap_fill"):
        tier, result = "T1", grade_t1(ex.type, ex.key, body.response)
    elif ex.type in ("error_correction", "transformation"):
        tier, result = "T2", grade_t2(ex.key, body.response)
        if result == "needs_ai":
            result, feedback = _ai_grade(db, user, ex.prompt, body.response, gp)
            if result == "correct":
                result = "correct_alt"  # not in the list: correct only via AI
    elif ex.type == "production":
        tier = "T3"
        result, feedback = _ai_grade(db, user, ex.prompt, body.response, gp)
    else:  # concept: learner compares with the model answer, then rates themself
        tier, result = "self", "unclear"

    att = Attempt(
        user_id=user.id,
        exercise_id=ex.id,
        response=body.response,
        result=result,
        grading_tier=tier,
        latency_ms=body.latency_ms,
        hint_level=body.hint_level,
        try_no=body.try_no,
        context=body.context,
        feedback=feedback,
    )
    db.add(att)
    db.flush()

    if feedback.get("ai_generated"):
        if tier == "T2" and result == "correct_alt":
            db.add(AcceptedAnswerCandidate(exercise_id=ex.id, text=body.response))  # 20.6 review queue
        feedback["error_ids"] = _record_ai_errors(db, user, att, body.response, feedback, gp.id if gp else None)
    elif result == "incorrect" and ex.key.get("error_tag") and ex.type != "mcq":
        src = ex.prompt.replace("___", body.response) if ex.type == "gap_fill" else body.response
        fix = ex.prompt.replace("___", str(ex.key["answer"])) if ex.type == "gap_fill" else str(ex.key["answer"])
        tag = ex.key["error_tag"]
        learning.record_error(
            db,
            user.id,
            attempt=att,
            source_text=src,
            corrected_text=fix,
            span="",
            tag=tag,
            severity="S2",
            certainty="error",
            explanation=ex.key.get("explanation", ""),
            grammar_point_id=ex.grammar_point_id,
        )
    state = learning.advance(
        db,
        user.id,
        ex.grammar_point_id,
        "diagnostic" if ex.phase == "diagnostic" or body.context == "placement" else "attempt",
    )
    db.commit()
    if ex.type == "production" and ai_on(user):
        background.add_task(top_up_production, user.id, ex.grammar_point_id)
    return {
        "attempt_id": str(att.id),
        "result": result,
        "grading_tier": tier,
        "feedback": feedback,
        "suggested_rating": suggested_rating(result, body.hint_level),
        "max_rating": learning_cap(result, body.hint_level),
        "state": state,
    }


def learning_cap(result: str, hint_level: int) -> int:
    return 1 if result == "incorrect" else {0: 4, 1: 3, 2: 2, 3: 1}[hint_level]


@authed.get("/exercises/{ex_id}/answer")
def reveal_answer(ex_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """26.2 criterion 3: refuse until the learner has made an attempt."""
    ex = db.get(Exercise, ex_id)
    if ex is None:
        raise HTTPException(404, "Không tìm thấy bài")
    tried = db.scalar(select(func.count(Attempt.id)).where(Attempt.user_id == user.id, Attempt.exercise_id == ex.id))
    if not tried:
        raise HTTPException(409, "Hãy tự trả lời trước khi xem đáp án")
    k = ex.key
    return {
        "answer": k.get("answer"),
        "accepted_answers": k.get("accepted_answers", []),
        "explanation": k.get("explanation", ""),
        "model_answer": k.get("model_answer"),
        "hints": ex.hints,
    }


# ---------- Reflex Lab ----------


@authed.get("/lab")
def lab(n: int = 10, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Mixed, unlabeled practice across points already studied (3B: interleaving, no labels)."""
    started = list(
        db.scalars(
            select(Mastery.grammar_point_id).where(
                Mastery.user_id == user.id, Mastery.state.notin_(["not_started", "diagnosed"])
            )
        )
    )
    if not started:
        return {"items": [], "reason": "no_lessons"}
    exs = list(
        db.scalars(
            select(Exercise).where(
                Exercise.grammar_point_id.in_(started), Exercise.phase == "practice", Exercise.type != "concept"
            )
        )
    )
    random.shuffle(exs)
    # interleave: never two items of the same point in a row when avoidable
    out: list[Exercise] = []
    pool = exs[:]
    while pool and len(out) < min(n, 30):
        pick = next((e for e in pool if not out or e.grammar_point_id != out[-1].grammar_point_id), pool[0])
        pool.remove(pick)
        out.append(pick)
    return {"items": [public_exercise(e) for e in out]}


# ---------- review ----------


@authed.get("/review/queue")
def review_queue(minutes: int | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    q = learning.build_queue(db, user.id, minutes or user.settings.get("daily_minutes"))
    out = []
    for row in q:
        item: ReviewItem = row["item"]
        entry = {
            "id": str(item.id),
            "item_type": item.item_type,
            "facet": item.facet,
            "priority": row["priority"],
            "recurring": row["recurring"],
            "due_at": item.due_at,
            "next_in": {str(r): days_text(d) for r, d in learning.preview(item).items()},
        }
        if item.item_type == "error":
            rec = db.get(ErrorRecord, item.error_record_id)
            if rec is None:
                continue
            entry["error"] = {
                "id": str(rec.id),
                "source_text": rec.source_text,
                "corrected_text": rec.corrected_text,
                "tag": rec.tag,
                "tag_label": ERROR_TAGS[rec.tag][1],
                "explanation": rec.explanation,
            }
        else:
            ex = learning.pick_exercise(db, user.id, item)
            if ex is None:
                continue
            entry["exercise"] = public_exercise(ex)
        out.append(entry)
    return {"items": out, "total_due": len(out), "catch_up": learning.catching_up(db, user.id)}


class RateIn(BaseModel):
    rating: int = Field(ge=1, le=4)
    attempt_id: uuid.UUID | None = None


@authed.post("/review/{item_id}/rate")
def rate(item_id: uuid.UUID, body: RateIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = db.get(ReviewItem, item_id)
    if item is None or item.user_id != user.id:
        raise HTTPException(404, "Không tìm thấy mục ôn tập")
    att = db.get(Attempt, body.attempt_id) if body.attempt_id else None
    if att is None or att.user_id != user.id:
        raise HTTPException(409, "Hãy làm bài trước khi tự chấm")
    rating = body.rating
    if att.grading_tier == "self" or att.result == "unclear":
        # learner's own judgement decides; record it so mastery can use it
        att.result = "correct" if rating >= 2 else "incorrect"
    rating = min(rating, learning_cap(att.result, att.hint_level))
    learning.apply_rating(db, item, rating, attempt=att)
    if item.error_record_id and (rec := db.get(ErrorRecord, item.error_record_id)):
        learning.update_error_status(db, rec)
    if item.grammar_point_id:
        learning.advance(db, user.id, item.grammar_point_id, "attempt")
    db.commit()
    return {"rating": rating, "next_due_at": item.due_at, "next_in": days_text(item.due_at)}


# ---------- error bank ----------


def error_row(rec: ErrorRecord, recurring: dict[str, int]) -> dict:
    return {
        "id": str(rec.id),
        "source_text": rec.source_text,
        "corrected_text": rec.corrected_text,
        "span": rec.span,
        "tag": rec.tag,
        "tag_label": ERROR_TAGS[rec.tag][1],
        "severity": rec.severity,
        "certainty": rec.certainty,
        "explanation": rec.explanation,
        "grammar_point_id": rec.grammar_point_id,
        "status": rec.status,
        "rewrite_sentence": rec.rewrite_sentence,
        "recurring": rec.tag in recurring,
        "occurrences": recurring.get(rec.tag, 1),
        "first_seen_at": rec.first_seen_at,
        "last_seen_at": rec.last_seen_at,
    }


@authed.get("/errors")
def list_errors(
    status: str | None = None,
    tag: str | None = None,
    limit: int = 50,
    offset: int = 0,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    q = select(ErrorRecord).where(ErrorRecord.user_id == user.id)
    if status:
        q = q.where(ErrorRecord.status == status)
    if tag:
        q = q.where(ErrorRecord.tag == tag)
    total = db.scalar(select(func.count()).select_from(q.subquery()))
    rows = db.scalars(q.order_by(ErrorRecord.last_seen_at.desc()).limit(min(limit, 200)).offset(offset))
    rec = learning.recurring_tags(db, user.id)
    return {"items": [error_row(r, rec) for r in rows], "total": total, "limit": limit, "offset": offset}


@authed.get("/errors/summary")
def errors_summary(user: User = Depends(current_user), db: Session = Depends(get_db)):
    n = datetime.now(UTC)

    def counts(start, end):
        return dict(
            db.execute(
                select(ErrorRecord.tag, func.count(ErrorRecord.id))
                .where(
                    ErrorRecord.user_id == user.id,
                    ErrorRecord.certainty == "error",
                    ErrorRecord.last_seen_at >= start,
                    ErrorRecord.last_seen_at < end,
                )
                .group_by(ErrorRecord.tag)
            ).all()
        )

    cur, prev = counts(n - timedelta(days=30), n), counts(n - timedelta(days=60), n - timedelta(days=30))
    tags = sorted(set(cur) | set(prev), key=lambda t: -cur.get(t, 0))
    return {
        "top": [
            {"tag": t, "label": ERROR_TAGS[t][1], "last_30d": cur.get(t, 0), "prev_30d": prev.get(t, 0)} for t in tags[:5]
        ],
        "recurring": learning.recurring_tags(db, user.id),
        "by_status": dict(
            db.execute(
                select(ErrorRecord.status, func.count(ErrorRecord.id))
                .where(ErrorRecord.user_id == user.id)
                .group_by(ErrorRecord.status)
            ).all()
        ),
    }


class RewriteIn(BaseModel):
    sentence: str = Field(min_length=1, max_length=1000)
    latency_ms: int | None = None
    hint_level: int = Field(0, ge=0, le=3)


@authed.post("/errors/{err_id}/rewrite")
def rewrite_error(err_id: uuid.UUID, body: RewriteIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """A new sentence in a new context that avoids the old error (3E, 22.1 'error' items)."""
    rec = db.get(ErrorRecord, err_id)
    if rec is None or rec.user_id != user.id:
        raise HTTPException(404, "Không tìm thấy lỗi")
    gp = db.get(GrammarPoint, rec.grammar_point_id) if rec.grammar_point_id else gp_for_tag(db, rec.tag)
    prompt = f"Viết một câu mới, ngữ cảnh khác, tránh lỗi: {ERROR_TAGS[rec.tag][1]}. Câu cũ: {rec.source_text}"
    result, feedback = _ai_grade(db, user, prompt, body.sentence, gp)
    att = Attempt(
        user_id=user.id,
        exercise_id=None,
        error_record_id=rec.id,
        response=body.sentence,
        result=result,
        grading_tier="T3" if feedback.get("ai_generated") else "self",
        latency_ms=body.latency_ms,
        hint_level=body.hint_level,
        context="review",
        feedback=feedback,
    )
    db.add(att)
    db.flush()
    if feedback.get("ai_generated"):
        feedback["error_ids"] = _record_ai_errors(db, user, att, body.sentence, feedback, gp.id if gp else None)
    if result in ("correct", "correct_alt") and not rec.rewrite_sentence:
        rec.rewrite_sentence = body.sentence
        learning.update_error_status(db, rec)
    db.commit()
    return {
        "attempt_id": str(att.id),
        "result": result,
        "feedback": feedback,
        "status": rec.status,
        "max_rating": learning_cap(result, body.hint_level),
    }


# ---------- home & progress ----------


@authed.get("/home")
def home(user: User = Depends(current_user), db: Session = Depends(get_db)):
    q = learning.build_queue(db, user.id, user.settings.get("daily_minutes"))
    states = {m.grammar_point_id: m.state for m in db.scalars(select(Mastery).where(Mastery.user_id == user.id))}
    diag = dict(
        db.execute(
            select(Exercise.grammar_point_id, func.avg(cast(Attempt.result.in_(["correct", "correct_alt"]), Integer)))
            .join(Attempt)
            .where(Attempt.user_id == user.id, Exercise.phase == "diagnostic")
            .group_by(Exercise.grammar_point_id)
        ).all()
    )
    gps = list(db.scalars(select(GrammarPoint).where(GrammarPoint.review_status.in_(VISIBLE))))
    todo = [g for g in gps if states.get(g.id, "not_started") in ("not_started", "diagnosed")]
    # adaptive order (5): weak diagnostic first, fully-correct diagnostic last, else curriculum order
    todo.sort(key=lambda g: (float(diag.get(g.id) or 0) >= 1.0, g.order))
    nxt = todo[0] if todo else None
    days = _study_days(db, user.id)
    today = datetime.now(remind.VN).date()
    monday = today - timedelta(days=today.weekday())
    exam = user.settings.get("exam_date")
    return {
        "streak_days": _streak(db, user.id, days),
        "week": [monday + timedelta(days=i) in days for i in range(7)],
        "today_index": today.weekday(),
        "days_to_exam": (date.fromisoformat(exam) - today).days if exam else None,
        "stickers": _stickers(db, user.id, days, states),
        "onboarded": user.onboarded_at is not None,
        "daily_minutes": user.settings.get("daily_minutes", 30),
        "review_due": len(q),
        "recurring_due": sum(1 for r in q if r["recurring"]),
        "catch_up": learning.catching_up(db, user.id),
        "next_lesson": {"id": nxt.id, "title": nxt.title, "can_shorten": float(diag.get(nxt.id) or 0) >= 1.0}
        if nxt
        else None,
        "top_errors": errors_summary(user, db)["top"][:5],
        "ai": ai_usage(db),
    }


@authed.get("/progress")
def progress(user: User = Depends(current_user), db: Session = Depends(get_db)):
    states = {m.grammar_point_id: m.state for m in db.scalars(select(Mastery).where(Mastery.user_id == user.id))}
    points = []
    rows = learning.mastery_rows(db, user.id)
    for g in db.scalars(select(GrammarPoint).where(GrammarPoint.review_status.in_(VISIBLE)).order_by(GrammarPoint.order)):
        points.append(
            {
                "id": g.id,
                "title": g.title,
                "state": states.get(g.id, "not_started"),
                **learning.mastery_components(db, user.id, g.id, rows),
            }
        )
    atts = list(
        db.execute(
            select(
                Attempt.result,
                Attempt.try_no,
                Attempt.hint_level,
                Attempt.latency_ms,
                Attempt.context,
                Attempt.created_at,
                Exercise.type,
            )
            .outerjoin(Exercise)
            .where(Attempt.user_id == user.id, Attempt.result != "unclear", Attempt.context.notin_(("knowledge", "vocab")))
        ).all()
    )
    ok = lambda r: r.result in ("correct", "correct_alt")  # noqa: E731

    def rate_of(rows):
        return round(100 * sum(map(ok, rows)) / len(rows)) if rows else None

    first = [a for a in atts if a.try_no == 1]
    prod = [a for a in atts if a.type == "production"]
    lat = [a.latency_ms for a in prod if a.latency_ms and ok(a)]
    delayed = list(
        db.scalars(
            select(ReviewLog.rating)
            .join(ReviewItem)
            .where(
                ReviewItem.user_id == user.id, ReviewItem.item_type.in_(learning.GRAMMAR_ITEMS), ReviewLog.elapsed_days >= 7
            )
        )
    )
    # weekly unlabeled accuracy, last 8 weeks (27.4)
    n = datetime.now(UTC)
    weeks = []
    for w in range(7, -1, -1):
        s, e = n - timedelta(weeks=w + 1), n - timedelta(weeks=w)
        rows = [a for a in atts if a.context in ("lab", "review") and s <= a.created_at < e]
        weeks.append({"week_start": s.date(), "accuracy": rate_of(rows), "n": len(rows)})
    rec = learning.recurring_tags(db, user.id)
    total_tags = db.scalar(
        select(func.count(func.distinct(ErrorRecord.tag))).where(
            ErrorRecord.user_id == user.id, ErrorRecord.certainty == "error"
        )
    )
    return {
        "points": points,
        "metrics": {
            "first_attempt_accuracy": rate_of(first),
            "no_hint_accuracy": rate_of([a for a in first if a.hint_level == 0]),
            "production_error_rate": 100 - rate_of(prod) if prod else None,
            "median_production_latency_s": round(statistics.median(lat) / 1000, 1) if lat else None,
            "recurring_error_rate": round(100 * len(rec) / total_tags) if total_tags else None,
            "delayed_retention": round(100 * sum(r >= 2 for r in delayed) / len(delayed)) if delayed else None,
            "attempts": len(atts),
        },
        "weekly_unlabeled": weeks,
        "streak_days": _streak(db, user.id),
        "topics": _topic_coverage(db, user.id),
    }


def _study_days(db: Session, user_id) -> set[date]:
    return {t.astimezone(remind.VN).date() for t in db.scalars(select(Attempt.created_at).where(Attempt.user_id == user_id))}


def _streak(db: Session, user_id, days: set[date] | None = None) -> int:
    """Days in a row with at least one answer, ending today or yesterday (today may not be studied yet)."""
    days = _study_days(db, user_id) if days is None else days
    day = datetime.now(remind.VN).date()
    if day not in days:
        day -= timedelta(days=1)
    n = 0
    while day in days:
        n, day = n + 1, day - timedelta(days=1)
    return n


def _longest_streak(days: set[date]) -> int:
    best = 0
    for d in days:
        if d - timedelta(days=1) not in days:  # only count from the start of a run
            n = 1
            while d + timedelta(days=n) in days:
                n += 1
            best = max(best, n)
    return best


def _stickers(db: Session, user_id, days: set[date], states: dict[str, str]) -> list[str]:
    """Rewards for real milestones, derived from the learner's data: nothing to store, nothing to lose."""
    lessons = sum(n >= 4 for n in _lesson_parts_done(db, user_id, states).values())
    correct = db.scalar(
        select(func.count(Attempt.id)).where(Attempt.user_id == user_id, Attempt.result.in_(["correct", "correct_alt"]))
    )
    tests = db.scalars(select(StageTest).where(StageTest.user_id == user_id, StageTest.finished_at.is_not(None))).all()
    passed = {t.stage_id for t in tests if t.total and t.score / t.total >= STAGE_TEST_PASS}
    longest = _longest_streak(days)
    earned = {
        "sprout": lessons >= 1,
        "ten": correct >= 10,
        "fire": longest >= 5,
        "books": lessons >= 10,
        "medal": bool(passed),
        "crown": any(t.total and t.score == t.total for t in tests),
        "rocket": longest >= 30,
        "cup": passed >= {st["id"] for st in content_ops.load_roadmap()},
    }
    return [name for name, ok in earned.items() if ok]


def _topic_coverage(db: Session, user_id) -> dict:
    """A topic counts once the learner has saved an idea from it or added vocabulary to it."""
    saved = select(IdeaCluster.topic_id).join(Favorite, Favorite.ref_id == IdeaCluster.id).where(Favorite.user_id == user_id)
    words = select(VocabChunk.topic_id).where(VocabChunk.user_id == user_id, VocabChunk.topic_id.is_not(None))
    touched = set(db.scalars(saved)) | set(db.scalars(words))
    return {"covered": len(touched), "total": db.scalar(select(func.count(Topic.id)))}


# ---------- reports, answer candidates ----------


class ReportIn(BaseModel):
    kind: Literal["content_issue", "ai_wrong"]
    ref_id: str = Field(max_length=200)
    note: str = Field(default="", max_length=2000)
    payload: dict = {}


@authed.post("/reports")
def create_report(body: ReportIn, db: Session = Depends(get_db)):
    db.add(Report(**body.model_dump()))
    db.commit()
    return {"ok": True}


@admin.get("/review-queue")
def admin_queue(db: Session = Depends(get_db)):
    cands = db.scalars(select(AcceptedAnswerCandidate).where(AcceptedAnswerCandidate.status == "pending")).all()
    reports = db.scalars(select(Report).where(Report.status == "open").order_by(Report.created_at.desc())).all()
    return {
        "candidates": [
            {"id": str(c.id), "exercise_id": c.exercise_id, "text": c.text, "created_at": c.created_at} for c in cands
        ],
        "reports": [
            {
                "id": str(r.id),
                "kind": r.kind,
                "ref_id": r.ref_id,
                "note": r.note,
                "payload": r.payload,
                "created_at": r.created_at,
            }
            for r in reports
        ],
    }


class DecisionIn(BaseModel):
    accept: bool


@admin.post("/candidates/{cid}")
def decide_candidate(cid: uuid.UUID, body: DecisionIn, db: Session = Depends(get_db)):
    c = db.get(AcceptedAnswerCandidate, cid)
    if c is None:
        raise HTTPException(404, "Không tìm thấy")
    c.status = "accepted" if body.accept else "rejected"
    db.commit()
    return {"status": c.status}


@admin.post("/reports/{rid}/close")
def close_report(rid: uuid.UUID, db: Session = Depends(get_db)):
    r = db.get(Report, rid)
    if r is None:
        raise HTTPException(404, "Không tìm thấy")
    r.status = "closed"
    db.commit()
    return {"ok": True}


class ChatGPTCallbackIn(BaseModel):
    callback_url: str = Field(max_length=4000)


@admin.get("/chatgpt")
def chatgpt_status(db: Session = Depends(get_db)):
    return chatgpt_web.status(db)


@admin.get("/chatgpt/login")
def chatgpt_login():
    """Open in the browser: goes to the OpenAI sign-in page. Afterwards copy the (failing) localhost:1455 URL."""
    # not a 3xx: the web's proxy on Cloudflare follows it and serves OpenAI's page under our own domain
    url = html.escape(chatgpt_web.start_login())
    return HTMLResponse(f'<meta http-equiv="refresh" content="0;url={url}"><a href="{url}">OpenAI</a>')


@admin.post("/chatgpt/callback")
def chatgpt_callback(body: ChatGPTCallbackIn, db: Session = Depends(get_db)):
    try:
        chatgpt_web.finish_login(db, body.callback_url)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    except (RuntimeError, httpx.HTTPError) as e:
        raise HTTPException(502, "OpenAI không đổi được code lấy token, hãy đăng nhập lại") from e
    return chatgpt_web.status(db)


@admin.delete("/chatgpt")
def chatgpt_logout(db: Session = Depends(get_db)):
    chatgpt_web.logout(db)
    return {"connected": False}


# ---------- daily reminder and backup (25.2, 25.3) ----------


@api.post("/cron/tick")
def cron_tick(x_cron_secret: str = Header(""), db: Session = Depends(get_db)):
    """Called hourly by the cron worker: a free server sleeps, so it cannot keep its own clock."""
    if not settings.cron_secret or not secrets.compare_digest(x_cron_secret.encode(), settings.cron_secret.encode()):
        raise HTTPException(404, "Không tìm thấy")
    return {"sent": remind.tick(db, lambda u: _export(u, db))}


# ---------- data export / import / delete (25.3) ----------

PERSONAL = [  # export order = insert order (FKs)
    ("benchmark_essays", BenchmarkEssay),
    ("writing_drafts", WritingDraft),
    ("attempts", Attempt),
    ("error_records", ErrorRecord),
    ("review_items", ReviewItem),
    ("review_logs", ReviewLog),
    ("mastery", Mastery),
    ("favorites", Favorite),
    ("vocab_chunks", VocabChunk),
    ("stage_tests", StageTest),
]


def _row(obj) -> dict:
    return {c.key: getattr(obj, c.key) for c in obj.__table__.columns}


def _jsonable(v):
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if isinstance(v, uuid.UUID):
        return str(v)
    return v


def _export(user: User, db: Session) -> dict:
    data = {
        "format": "grammaros-export",
        "version": 1,
        "exported_at": datetime.now(UTC).isoformat(),
        "settings": user.settings,
        "onboarded_at": _jsonable(user.onboarded_at),
    }
    for name, model in PERSONAL:
        if model is ReviewLog:
            rows = db.scalars(select(ReviewLog).join(ReviewItem).where(ReviewItem.user_id == user.id))
        else:
            rows = db.scalars(select(model).where(model.user_id == user.id))
        data[name] = [{k: _jsonable(v) for k, v in _row(r).items()} for r in rows]
    # attempts point at these, and another database would not have them
    used = select(Attempt.exercise_id).where(Attempt.user_id == user.id)
    gen = db.scalars(select(Exercise).where(Exercise.phase == "generated", Exercise.id.in_(used)))
    data["generated_exercises"] = [_row(e) for e in gen]
    return data


def _restore_generated(db: Session, rows: list[dict]) -> None:
    """Only adds missing AI situations: a file must never overwrite authored content."""
    for r in rows:
        if r["type"] != "production" or ":ai_" not in r["id"] or db.get(Exercise, r["id"]):
            continue
        db.add(Exercise(**{**r, "phase": "generated", "facet": "production"}))
    db.flush()


@authed.get("/data/export")
def export_data(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return JSONResponse(_export(user, db), headers={"Content-Disposition": 'attachment; filename="grammaros-export.json"'})


@authed.get("/data/export.csv")
def export_csv(
    table: Literal["attempts", "error_records", "review_logs", "benchmark_essays", "writing_drafts"],
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    items = _export(user, db)[table]
    buf = io.StringIO()
    if items:
        w = csv.DictWriter(buf, fieldnames=list(items[0]))
        w.writeheader()
        for it in items:
            w.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v for k, v in it.items()})
    return Response(
        "﻿" + buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{table}.csv"'},
    )


def _wipe(db: Session, user: User) -> None:
    item_ids = select(ReviewItem.id).where(ReviewItem.user_id == user.id)
    db.execute(delete(ReviewLog).where(ReviewLog.item_id.in_(item_ids)))
    db.execute(delete(ReviewItem).where(ReviewItem.user_id == user.id))
    db.execute(delete(ErrorRecord).where(ErrorRecord.user_id == user.id))
    db.execute(delete(Attempt).where(Attempt.user_id == user.id))
    db.execute(delete(Mastery).where(Mastery.user_id == user.id))
    db.execute(delete(BenchmarkEssay).where(BenchmarkEssay.user_id == user.id))
    db.execute(delete(WritingDraft).where(WritingDraft.user_id == user.id))
    db.execute(delete(Favorite).where(Favorite.user_id == user.id))
    db.execute(delete(VocabChunk).where(VocabChunk.user_id == user.id))
    db.execute(delete(StageTest).where(StageTest.user_id == user.id))


def _parse(model, row: dict, user_id) -> object:
    cols = {c.key: c for c in model.__table__.columns}
    clean = {}
    for k, v in row.items():
        if k not in cols:
            continue
        py = cols[k].type.python_type if not isinstance(v, (dict, list)) else None
        if v is not None and py is datetime:
            v = datetime.fromisoformat(v)
        elif v is not None and py is date:
            v = date.fromisoformat(v)
        elif v is not None and py is uuid.UUID:
            v = uuid.UUID(v)
        clean[k] = v
    if "user_id" in cols:
        clean["user_id"] = user_id
    return model(**clean)


@authed.post("/data/import")
def import_data(data: dict, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Replace all personal data with an export file. All-or-nothing."""
    if data.get("format") != "grammaros-export":
        raise HTTPException(422, "Tệp không phải bản xuất của GrammarOS")
    try:
        _wipe(db, user)
        epoch = session_epoch(user)
        # an old backup must not revive sessions that a password change signed out
        user.settings = {**(data.get("settings") or user.settings), "session_epoch": epoch}
        _restore_generated(db, data.get("generated_exercises", []))
        user.onboarded_at = datetime.fromisoformat(data["onboarded_at"]) if data.get("onboarded_at") else None
        # error_records <-> attempts reference each other: insert attempts without the link first
        atts = [_parse(Attempt, r, user.id) for r in data.get("attempts", [])]
        links = {a.id: a.error_record_id for a in atts}
        for a in atts:
            a.error_record_id = None
        for name, model in PERSONAL:
            objs = atts if model is Attempt else [_parse(model, r, user.id) for r in data.get(name, [])]
            db.add_all(objs)
            db.flush()
        for a in atts:
            a.error_record_id = links[a.id]
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(422, f"Không nhập được dữ liệu, chưa có gì thay đổi: {type(e).__name__}") from None
    return {"ok": True, "counts": {name: len(data.get(name, [])) for name, _ in PERSONAL}}


@authed.delete("/data")
def delete_data(user: User = Depends(current_user), db: Session = Depends(get_db)):
    _wipe(db, user)
    user.onboarded_at = None
    db.commit()
    return {"ok": True}


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=2000)


class ChatIn(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    history: list[ChatTurn] = Field(default=[], max_length=10)
    screen: str = Field(default="", max_length=6000)
    grammar_id: str | None = None


def learner_record(user: User, db: Session) -> str:
    """What the chat may know about this learner: progress only, never email or their writing."""
    h = home(user, db)
    s = user.settings
    stages = grammar_roadmap(user, db)["stages"]
    nxt = h["next_lesson"]
    if nxt:
        where = next((n for n, st in enumerate(stages, 1) if any(i["id"] == nxt["id"] for i in st["items"])), "?")
        nxt = f"{nxt['title']} (in stage {where}, not started yet)"
    lines = [
        f"Today: {datetime.now(remind.VN).date()}. Study time per day: {h['daily_minutes']} minutes. "
        f"Target band: {s.get('target_band') or 'not set'}. Exam date: {s.get('exam_date') or 'not set'}.",
        f"Study streak: {h['streak_days']} days. Review items due today: {h['review_due']} "
        f"({h['recurring_due']} are repeated errors).",
        f"Next lesson suggested: {nxt or 'none, all started'}.",
        "Most frequent errors, last 30 days: "
        + (", ".join(f"{e['label']} ({e['last_30d']})" for e in h["top_errors"]) or "none recorded")
        + ".",
        "Roadmap. A lesson is finished when its 4 parts are done; each stage has one end-of-stage test, "
        "which opens when all its lessons are finished:",
    ]
    for n, st in enumerate(stages, 1):
        items, test = st["items"], st["test"]
        finished = sum(i["parts_done"] >= 4 for i in items)
        if test["best"]:
            result = "passed" if test["passed"] else "not passed (needs 80%)"
            status = f"taken, best {test['best']['score']}/{test['best']['total']}, {result}"
        else:
            status = "open, NOT taken yet" if test["unlocked"] else "locked, not taken"
        lines.append(f"- Stage {n} '{st['title_vi']}': {finished}/{len(items)} lessons finished. Test: {status}.")
        started = [
            f"{i['title']} ({i['parts_done']}/4 parts, mastery {i['state']})"
            for i in items
            if i["parts_done"] or i["state"] not in ("not_started", "planned")
        ]
        if started:
            lines.append("  Started: " + "; ".join(started))
    return "\n".join(lines)


@authed.post("/chat")
def chat(body: ChatIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not ai_on(user):
        raise HTTPException(409, "AI đang tắt. Bật lại trong Cài đặt để hỏi đáp.")
    gp = db.get(GrammarPoint, body.grammar_id) if body.grammar_id else None
    try:
        history = [t.model_dump() for t in body.history]
        band = learning.example_band(db, user.id)
        out = ai.chat_answer(db, body.question, history, body.screen, gp, learner_record(user, db), band)
    except ai.AIUnavailable:
        raise HTTPException(503, "AI chưa trả lời được lúc này. Bạn thử lại sau ít phút nhé.") from None
    return {"answer_vi": out["answer_vi"], "ai_generated": True}


@authed.get("/ai/usage")
def get_ai_usage(db: Session = Depends(get_db)):
    recent = db.scalars(select(AiCallLog).order_by(AiCallLog.created_at.desc()).limit(50)).all()
    return {
        **ai_usage(db),
        "recent": [
            {
                "task": r.task,
                "model": r.model,
                "tokens_in": r.tokens_in,
                "tokens_out": r.tokens_out,
                "latency_ms": r.latency_ms,
                "validation_result": r.validation_result,
                "created_at": r.created_at,
            }
            for r in recent
        ],
    }


app.include_router(api)
app.include_router(authed)
app.include_router(admin)
app.include_router(knowledge.router)
app.include_router(writing.router)
app.include_router(vocab.router)
