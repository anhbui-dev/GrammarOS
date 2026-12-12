"""Gọi ChatGPT bằng chính tài khoản của chủ app: đăng nhập OAuth (client của Codex CLI) rồi gọi
chatgpt.com/backend-api/codex/responses. Không có API key, không tính tiền API, dùng quota gói ChatGPT.

Giao thức lấy từ github.com/EvanZhouDev/openai-oauth (Apache-2.0). Không chính thức: OpenAI đổi là hỏng, khi đó
LLMClient chuyển sang provider kế tiếp. OpenAI chỉ cho redirect về localhost:1455, nên người dùng copy URL lỗi
của trình duyệt dán lại (finish_login). Token nằm trong bảng chatgpt_auth, sống qua restart của Render.
"""

import base64
import hashlib
import json
import re
import secrets
import time
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlencode, urlparse

import httpx
from sqlalchemy.orm import Session

from .config import settings
from .models import ChatGPTAuth

CLIENT_ID = "app_EMoamEEZ73f0CkXaXp7hrann"
ISSUER = "https://auth.openai.com"
REDIRECT_URI = "http://localhost:1455/auth/callback"
SCOPE = "openid profile email offline_access"
BASE = "https://chatgpt.com/backend-api/codex"
CLIENT_VERSION = "0.144.1"  # catalog /models đòi một số phiên bản Codex; bản này thư viện gốc đang dùng
LITE_HEADER = "x-openai-internal-codex-responses-lite"
LOGIN_TTL_S = 600

# shortcut: đăng nhập đang chờ nằm trong RAM của một process; đủ cho 1 instance Render, nâng cấp khi chạy nhiều worker
_pending: dict[str, tuple[str, float]] = {}
_catalog: dict[str, tuple[float, dict]] = {}

# không có response_format → nói thật rõ, và parse_json vẫn bóc JSON khỏi ```json … ```
FORMAT_RULE = """

[Output format - mandatory]: Your entire reply is fed straight into a JSON parser.
- Output exactly ONE JSON object that follows the schema above, starting with { and ending with }.
- No markdown, no ``` fences, no explanations, no text before or after the object.
- Put a comma between every array element and every key-value pair; no trailing commas, no comments.
- Use double quotes; escape any double quote inside a string as \\".
- Before finishing, check that every { [ " is closed. Do not stop early."""


class NotConnected(RuntimeError):
    pass


def _b64url(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def jwt_claims(token: str | None) -> dict:
    try:
        payload = (token or "").split(".")[1]
        return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    except (IndexError, ValueError):
        return {}


def account_id(*tokens: str | None) -> str | None:
    for t in tokens:
        c = jwt_claims(t)
        auth = c.get("https://api.openai.com/auth")
        if isinstance(auth, dict) and auth.get("chatgpt_account_id"):
            return auth["chatgpt_account_id"]
        if c.get("chatgpt_account_id"):
            return c["chatgpt_account_id"]
        orgs = c.get("organizations")
        if isinstance(orgs, list) and orgs and isinstance(orgs[0], dict) and orgs[0].get("id"):
            return orgs[0]["id"]
    return None


# ---------- đăng nhập ----------


def start_login() -> str:
    """URL để mở trong trình duyệt. Giữ code_verifier theo state cho tới khi finish_login."""
    now = time.time()
    for s in [s for s, (_, exp) in _pending.items() if exp < now]:
        del _pending[s]
    state, verifier = _b64url(secrets.token_bytes(24)), _b64url(secrets.token_bytes(48))
    _pending[state] = (verifier, now + LOGIN_TTL_S)
    q = {
        "response_type": "code",
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPE,
        "state": state,
        "code_challenge": _b64url(hashlib.sha256(verifier.encode()).digest()),
        "code_challenge_method": "S256",
        "id_token_add_organizations": "true",
        "codex_cli_simplified_flow": "true",
    }
    return f"{ISSUER}/oauth/authorize?{urlencode(q)}"


def _token_request(encoding: str, body: dict) -> dict:
    kw = {"data": body} if encoding == "form" else {"json": body}
    r = httpx.post(f"{ISSUER}/oauth/token", timeout=20, **kw)
    if r.status_code >= 400:
        raise RuntimeError(f"OpenAI từ chối đăng nhập ({r.status_code})")  # không đưa body vào: có thể lặp lại token
    return r.json()


def _save(db: Session, tok: dict) -> ChatGPTAuth:
    row = db.get(ChatGPTAuth, 1) or ChatGPTAuth(id=1)
    row.access_token = tok["access_token"]
    row.refresh_token = tok.get("refresh_token") or row.refresh_token
    row.id_token = tok.get("id_token") or row.id_token
    row.account_id = account_id(tok.get("id_token"), tok["access_token"]) or row.account_id
    exp = jwt_claims(tok["access_token"]).get("exp")
    row.expires_at = (
        datetime.fromtimestamp(exp, UTC) if exp else datetime.now(UTC) + timedelta(seconds=tok.get("expires_in", 3000))
    )
    if not row.account_id:
        raise RuntimeError("Token không có account id của ChatGPT")
    db.add(row)
    db.commit()
    return row


def finish_login(db: Session, callback_url: str) -> ChatGPTAuth:
    """callback_url: URL http://localhost:1455/auth/callback?code=…&state=… copy từ thanh địa chỉ."""
    q = parse_qs(urlparse(callback_url.strip()).query)
    state, code = (q.get(k, [""])[0] for k in ("state", "code"))
    entry = _pending.pop(state, None)
    if not entry or entry[1] < time.time():
        raise ValueError("Phiên đăng nhập đã hết hạn hoặc sai state, hãy bấm đăng nhập lại")
    if not code:
        raise ValueError("URL không có code")
    return _save(
        db,
        _token_request(
            "form",
            {
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": REDIRECT_URI,
                "client_id": CLIENT_ID,
                "code_verifier": entry[0],
            },
        ),
    )


def status(db: Session) -> dict:
    row = db.get(ChatGPTAuth, 1)
    if not row:
        return {"connected": False}
    return {"connected": True, "account_id": row.account_id, "updated_at": row.updated_at}


def connected(db: Session) -> bool:
    return db.get(ChatGPTAuth, 1) is not None


def logout(db: Session) -> None:
    if row := db.get(ChatGPTAuth, 1):
        db.delete(row)
        db.commit()
    _catalog.clear()


def _fresh(db: Session) -> ChatGPTAuth:
    row = db.get(ChatGPTAuth, 1)
    if not row:
        raise NotConnected("Chưa đăng nhập ChatGPT")
    if row.expires_at - datetime.now(UTC) > timedelta(seconds=120):
        return row
    if not row.refresh_token:
        raise NotConnected("Phiên ChatGPT hết hạn, hãy đăng nhập lại")
    try:
        tok = _token_request(
            "json", {"grant_type": "refresh_token", "refresh_token": row.refresh_token, "client_id": CLIENT_ID}
        )
    except RuntimeError as e:
        raise NotConnected("Phiên ChatGPT hết hạn, hãy đăng nhập lại") from e
    return _save(db, tok)


# ---------- gọi model ----------


def _headers(row: ChatGPTAuth) -> dict:
    return {"Authorization": f"Bearer {row.access_token}", "chatgpt-account-id": row.account_id}


def _model_info(row: ChatGPTAuth, model: str) -> dict:
    """Catalog của Codex: model nào đòi 'responses lite' (instructions chuyển thành tin nhắn developer)."""
    hit = _catalog.get(row.account_id)
    if not hit or hit[0] < time.time():
        try:
            r = httpx.get(f"{BASE}/models", params={"client_version": CLIENT_VERSION}, headers=_headers(row), timeout=15)
            r.raise_for_status()
            hit = (time.time() + 300, {m["slug"]: m for m in r.json().get("models", []) if "slug" in m})
        except (httpx.HTTPError, ValueError):
            hit = (time.time() + 60, {})  # catalog hỏng thì gọi như model thường
        _catalog[row.account_id] = hit
    return hit[1].get(model, {})


def build_body(system: str, user: str, model: str, lite: bool) -> dict:
    body = {
        "model": model,
        "instructions": system,
        "input": [{"role": "user", "content": [{"type": "input_text", "text": user + FORMAT_RULE}]}],
        "store": False,
        "stream": True,
        "include": ["reasoning.encrypted_content"],
        "reasoning": {"effort": settings.chatgpt_reasoning_effort},
    }
    if settings.chatgpt_service_tier:
        body["service_tier"] = settings.chatgpt_service_tier
    if lite:
        body["input"].insert(0, {"role": "developer", "content": [{"type": "input_text", "text": system}]})
        body["instructions"] = ""
        body["reasoning"]["context"] = "all_turns"
    return body


def read_sse(lines) -> str:
    """Gộp stream của Responses API thành văn bản. Ném RuntimeError nếu server báo lỗi."""
    deltas: list[str] = []
    final = ""
    event = ""
    for line in lines:
        if line.startswith("event:"):
            event = line[6:].strip()
        elif line.startswith("data:"):
            try:
                data = json.loads(line[5:].strip())
            except json.JSONDecodeError:
                continue
            kind = data.get("type") or event
            if kind == "response.output_text.delta":
                deltas.append(data.get("delta", ""))
            elif kind in ("response.failed", "error", "response.incomplete"):
                err = (data.get("response") or {}).get("error") or data.get("error") or {}
                raise RuntimeError(f"ChatGPT báo lỗi: {err.get('code') or kind}")
            elif kind == "response.completed":
                for item in (data.get("response") or {}).get("output") or []:
                    for c in item.get("content") or []:
                        if c.get("type") == "output_text":
                            final += c.get("text", "")
    return "".join(deltas) or final


def generate(db: Session, system: str, user: str, model: str, timeout: float) -> str:
    row = _fresh(db)
    lite = bool(_model_info(row, model).get("use_responses_lite"))
    headers = {**_headers(row), "Accept": "text/event-stream", **({LITE_HEADER: "true"} if lite else {})}
    body = build_body(system, user, model, lite)
    while True:
        with httpx.stream("POST", f"{BASE}/responses", json=body, headers=headers, timeout=timeout) as r:
            if r.status_code == 401:
                raise NotConnected("ChatGPT từ chối token, hãy đăng nhập lại")
            if r.status_code == 400 and body.pop("service_tier", None):
                continue  # this plan or model has no fast mode: same call at normal speed
            r.raise_for_status()
            text = read_sse(r.iter_lines())
        break
    if not text:
        raise RuntimeError("ChatGPT trả về rỗng")
    return text


def parse_json(text: str) -> dict:
    """Bỏ ```json``` / lời dẫn quanh object. Ném JSONDecodeError nếu vẫn hỏng."""
    start, end = text.find("{"), text.rfind("}")
    s = text[start : end + 1] if 0 <= start < end else text
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        pass
    # quên phẩy giữa 2 object trong mảng, hoặc phẩy thừa trước ] }
    s = re.sub(r",(\s*[\]}])", r"\1", re.sub(r"\}(\s*)\{", r"},\1{", s))
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        # output bị cắt: {"items": [... item cuối đủ} thiếu "]}": giữ các item đã trọn
        return json.loads(s + "]}")
