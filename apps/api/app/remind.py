"""Daily Telegram reminder with the learner's backup file attached (25.2, 25.3)."""

import json
import logging
from collections.abc import Callable
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import learning
from .config import settings
from .models import Attempt, User
from .taxonomy import ERROR_TAGS

log = logging.getLogger("grammaros.remind")
logging.getLogger("httpx").setLevel(logging.WARNING)  # its request lines would print the bot token
VN = timezone(timedelta(hours=7))  # no daylight saving, and no tzdata needed on Windows


def message(db: Session, user: User, now: datetime) -> str:
    if learning.catching_up(db, user.id, now):
        lines = ["GrammarOS: chào mừng bạn quay lại. Hôm nay chỉ cần ôn phần quan trọng nhất."]
    else:
        due = len(learning.build_queue(db, user.id, user.settings.get("daily_minutes"), now))
        lines = [f"GrammarOS: hôm nay có {due} mục cần ôn." if due else "GrammarOS: hôm nay chưa có mục đến hạn."]
    if now.weekday() == 6:
        lines.append(weekly_summary(db, user, now))
    lines.append(settings.web_origin)
    return "\n".join(lines)


def weekly_summary(db: Session, user: User, now: datetime) -> str:
    def wrong(start: datetime, end: datetime) -> int:
        return db.scalar(
            select(func.count(Attempt.id)).where(
                Attempt.user_id == user.id,
                Attempt.result == "incorrect",
                Attempt.created_at >= start,
                Attempt.created_at < end,
            )
        )

    week = timedelta(days=7)
    this, last = wrong(now - week, now), wrong(now - 2 * week, now - week)
    out = f"Tuần này: {this} câu sai (tuần trước {last})."
    if tags := learning.recurring_tags(db, user.id, now):
        out += " Cần ôn: " + ", ".join(ERROR_TAGS[t][1] for t in sorted(tags, key=tags.get, reverse=True)[:3]) + "."
    return out


def _call(method: str, **kwargs) -> None:
    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/{method}"
    httpx.post(url, timeout=30, **kwargs).raise_for_status()


def tick(db: Session, export: Callable[[User], dict]) -> int:
    """Once a day per learner, at the first call at or after their reminder hour."""
    if not settings.telegram_bot_token:
        return 0
    now = datetime.now(VN)
    today, sent = str(now.date()), 0
    for user in db.scalars(select(User)):
        s = user.settings
        chat = s.get("telegram_chat_id")
        if not chat or s.get("last_reminded") == today or now.strftime("%H:%M") < s.get("reminder_time", "20:00"):
            continue
        try:
            _call("sendMessage", json={"chat_id": chat, "text": message(db, user, now)})
            backup = json.dumps(export(user), ensure_ascii=False).encode()
            _call(
                "sendDocument",
                data={"chat_id": chat, "caption": "Bản sao lưu. Khôi phục ở Cài đặt."},
                files={"document": (f"grammaros-{today}.json", backup, "application/json")},
            )
        except httpx.HTTPError as e:
            # type and status only: the message of an HTTP error carries the URL, and the URL carries the token
            status = getattr(getattr(e, "response", None), "status_code", "")
            log.warning("telegram failed: %s %s", type(e).__name__, status)
            continue
        user.settings = {**s, "last_reminded": today}
        db.commit()
        sent += 1
    return sent
