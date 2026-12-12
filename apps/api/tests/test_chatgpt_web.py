import base64
import json
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from app import chatgpt_web
from app.models import ChatGPTAuth


def jwt(claims: dict) -> str:
    enc = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()  # noqa: E731
    return f"{enc({'alg': 'none'})}.{enc(claims)}.sig"


def test_account_id_from_the_token_claims():
    assert chatgpt_web.account_id(jwt({"https://api.openai.com/auth": {"chatgpt_account_id": "A"}})) == "A"
    assert chatgpt_web.account_id("junk", jwt({"organizations": [{"id": "O"}]})) == "O"
    assert chatgpt_web.account_id("junk", None) is None


def test_login_url_carries_pkce_and_the_only_redirect_openai_accepts():
    q = parse_qs(urlparse(chatgpt_web.start_login()).query)
    assert q["redirect_uri"] == ["http://localhost:1455/auth/callback"]
    assert q["code_challenge_method"] == ["S256"] and q["state"][0] in chatgpt_web._pending


def test_callback_rejects_unknown_state_and_missing_code(db):
    with pytest.raises(ValueError):
        chatgpt_web.finish_login(db, "http://localhost:1455/auth/callback?code=c&state=nope")
    state = parse_qs(urlparse(chatgpt_web.start_login()).query)["state"][0]
    with pytest.raises(ValueError):
        chatgpt_web.finish_login(db, f"http://localhost:1455/auth/callback?state={state}")


def test_callback_exchanges_code_and_stores_tokens(db, monkeypatch):
    access = jwt({"exp": int((datetime.now(UTC) + timedelta(hours=1)).timestamp()), "chatgpt_account_id": "acc1"})
    seen = {}

    def fake_post(url, timeout, **kw):
        seen.update(url=url, **kw)
        return httpx.Response(200, json={"access_token": access, "refresh_token": "r1"}, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", fake_post)
    url = chatgpt_web.start_login()
    q = parse_qs(urlparse(url).query)
    chatgpt_web.finish_login(db, f"http://localhost:1455/auth/callback?code=thecode&state={q['state'][0]}")
    assert seen["data"]["code"] == "thecode" and seen["data"]["code_verifier"]
    row = db.get(ChatGPTAuth, 1)
    assert (row.account_id, row.refresh_token) == ("acc1", "r1")
    assert chatgpt_web.status(db)["connected"] is True


def test_expired_token_is_refreshed_and_rotated(db, monkeypatch):
    new = jwt({"exp": int((datetime.now(UTC) + timedelta(hours=1)).timestamp()), "chatgpt_account_id": "acc1"})
    db.add(ChatGPTAuth(id=1, access_token="old", refresh_token="r1", account_id="acc1", expires_at=datetime.now(UTC)))
    db.commit()
    monkeypatch.setattr(
        httpx,
        "post",
        lambda url, timeout, **kw: httpx.Response(
            200, json={"access_token": new, "refresh_token": "r2"}, request=httpx.Request("POST", url)
        ),
    )
    row = chatgpt_web._fresh(db)
    assert (row.access_token, row.refresh_token) == (new, "r2")


def test_dead_refresh_token_means_log_in_again(db, monkeypatch):
    db.add(ChatGPTAuth(id=1, access_token="old", refresh_token="r1", account_id="acc1", expires_at=datetime.now(UTC)))
    db.commit()
    monkeypatch.setattr(httpx, "post", lambda url, timeout, **kw: httpx.Response(401, request=httpx.Request("POST", url)))
    with pytest.raises(chatgpt_web.NotConnected):
        chatgpt_web._fresh(db)


def test_sse_text_from_deltas_or_the_completed_event():
    deltas = [
        'data: {"type":"response.output_text.delta","delta":"{\\"a\\""}',
        'data: {"type":"response.output_text.delta","delta":": 1}"}',
    ]
    assert chatgpt_web.read_sse(deltas) == '{"a": 1}'
    done = {"type": "response.completed", "response": {"output": [{"content": [{"type": "output_text", "text": "hi"}]}]}}
    assert chatgpt_web.read_sse([f"data: {json.dumps(done)}"]) == "hi"
    with pytest.raises(RuntimeError):
        chatgpt_web.read_sse(['data: {"type":"response.failed","response":{"error":{"code":"rate_limit"}}}'])


def test_lite_models_get_the_system_prompt_as_a_developer_message():
    plain = chatgpt_web.build_body("sys", "usr", "m", lite=False)
    assert plain["instructions"] == "sys" and [i["role"] for i in plain["input"]] == ["user"]
    lite = chatgpt_web.build_body("sys", "usr", "m", lite=True)
    assert lite["instructions"] == "" and [i["role"] for i in lite["input"]] == ["developer", "user"]


def test_fast_mode_is_dropped_when_refused(db, monkeypatch):
    later = datetime.now(UTC) + timedelta(hours=1)
    db.add(ChatGPTAuth(id=1, access_token="a", account_id="acc", expires_at=later))
    db.commit()
    monkeypatch.setattr(chatgpt_web, "_model_info", lambda row, model: {})
    tiers = []

    @contextmanager
    def fake_stream(method, url, json, headers, timeout):
        tiers.append(json.get("service_tier"))
        sse = 'data: {"type":"response.output_text.delta","delta":"ok"}'
        yield httpx.Response(400 if "service_tier" in json else 200, text=sse, request=httpx.Request(method, url))

    monkeypatch.setattr(httpx, "stream", fake_stream)
    assert chatgpt_web.generate(db, "s", "u", "m", 5) == "ok"
    assert tiers == ["priority", None]


def test_admin_endpoints(client, db, monkeypatch):
    assert client.get("/api/v1/admin/chatgpt").json() == {"connected": False}
    r = client.get("/api/v1/admin/chatgpt/login", follow_redirects=False)
    assert r.status_code == 200 and 'url=https://auth.openai.com/oauth/authorize?' in r.text  # never a 3xx
    assert (
        client.post(
            "/api/v1/admin/chatgpt/callback", json={"callback_url": "http://localhost:1455/x?code=c&state=bad"}
        ).status_code
        == 400
    )
    db.add(ChatGPTAuth(id=1, access_token="a", account_id="acc", expires_at=datetime.now(UTC)))
    db.commit()
    assert client.delete("/api/v1/admin/chatgpt").json() == {"connected": False}
    assert client.get("/api/v1/admin/chatgpt").json() == {"connected": False}
