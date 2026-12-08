"""Email + password accounts: argon2 hashes, signed HttpOnly session cookie carrying the user id."""

import re
import time
import uuid
from collections import defaultdict, deque

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from fastapi import Depends, HTTPException, Request, Response
from itsdangerous import BadSignature, SignatureExpired, TimestampSigner
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .models import User

COOKIE = "grammaros_session"
MAX_AGE = 60 * 60 * 24 * 30
DEFAULT_SETTINGS = {"daily_minutes": 30, "ai_enabled": True, "spelling_variety": "en-GB"}
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_ph = PasswordHasher()
_signer = TimestampSigner(settings.session_secret)
# A hash to verify against when the email is unknown, so timing does not reveal which emails exist.
_DUMMY_HASH = _ph.hash("not-a-real-password")


def normalize_email(email: str) -> str:
    return email.strip().lower()


def hash_password(password: str) -> str:
    return _ph.hash(password)


def check_password(user: User | None, password: str) -> bool:
    stored = user.password_hash if user and user.password_hash else None
    try:
        ok = _ph.verify(stored or _DUMMY_HASH, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False
    return ok and stored is not None


def find_user(db: Session, email: str) -> User | None:
    return db.scalars(select(User).where(func.lower(User.email) == normalize_email(email))).first()


def session_epoch(user: User) -> int:
    """Bumped by a password change, which signs out every other device."""
    return int((user.settings or {}).get("session_epoch", 0))


def set_session(resp: Response, user: User) -> None:
    resp.set_cookie(
        COOKIE,
        _signer.sign(f"{user.id}:{session_epoch(user)}".encode()).decode(),
        max_age=MAX_AGE,
        httponly=True,
        samesite="lax",
        secure=settings.web_origin.startswith("https"),
    )


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(COOKIE)
    if not token:
        raise HTTPException(401, "Cần đăng nhập")
    try:
        uid, _, epoch = _signer.unsign(token, max_age=MAX_AGE).decode().partition(":")
        user_id = uuid.UUID(uid)
    except (BadSignature, SignatureExpired, ValueError):
        raise HTTPException(401, "Phiên đăng nhập đã hết hạn") from None
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(401, "Tài khoản không còn tồn tại")
    if (epoch or "0") != str(session_epoch(user)):  # cookies from before epochs carry none: they count as 0
        raise HTTPException(401, "Phiên đăng nhập đã hết hạn")
    return user


class Throttle:
    """In-process limit on failed logins per client IP.

    shortcut: memory only and per process; move to the database or Redis if the API runs on several workers."""

    def __init__(self, max_failures: int = 10, window_s: int = 15 * 60):
        self.max, self.window = max_failures, window_s
        self.fails: dict[str, deque[float]] = defaultdict(deque)

    def blocked(self, key: str) -> bool:
        q, now = self.fails[key], time.monotonic()
        while q and now - q[0] > self.window:
            q.popleft()
        return len(q) >= self.max

    def fail(self, key: str) -> None:
        self.fails[key].append(time.monotonic())

    def reset(self, key: str) -> None:
        self.fails.pop(key, None)


login_throttle = Throttle()


def is_admin(db: Session, user: User) -> bool:
    """The first account registered reviews shared content (answer candidates, content reports)."""
    first = db.scalars(select(User.id).where(User.email.is_not(None)).order_by(User.created_at).limit(1)).first()
    return first == user.id


def require_admin(user: User = Depends(current_user), db: Session = Depends(get_db)) -> User:
    if not is_admin(db, user):
        raise HTTPException(403, "Chỉ tài khoản quản trị mới duyệt được nội dung dùng chung")
    return user
