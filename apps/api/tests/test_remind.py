from datetime import timedelta

from app import learning, remind
from app.models import ReviewItem, ReviewLog

PROMPT = "w2_automation"


def _tick(client, secret):
    return client.post("/api/v1/cron/tick", headers={"x-cron-secret": secret})


def test_tick_needs_the_secret_and_sends_once_a_day(client, monkeypatch):
    calls = []
    monkeypatch.setattr(remind, "_call", lambda method, **kw: calls.append((method, kw)))
    assert _tick(client, "").status_code == 404  # no secret configured: the endpoint does not exist
    monkeypatch.setattr(remind.settings, "cron_secret", "s3cret")
    monkeypatch.setattr(remind.settings, "telegram_bot_token", "t")
    assert _tick(client, "wrong").status_code == 404
    assert _tick(client, "s3cret").json() == {"sent": 0}  # no chat id yet
    assert client.put("/api/v1/settings", json={"telegram_chat_id": "abc"}).status_code == 422
    client.put("/api/v1/settings", json={"telegram_chat_id": "12345", "reminder_time": "00:00"})
    assert _tick(client, "s3cret").json() == {"sent": 1}
    assert _tick(client, "s3cret").json() == {"sent": 0}
    assert [m for m, _ in calls] == ["sendMessage", "sendDocument"]
    assert b"grammaros-export" in calls[1][1]["files"]["document"][1]


def test_catching_up_after_days_off(client, db, user):
    item = learning.new_item(db, user.id, "concept", grammar_point_id="grammar_sva_001")
    db.commit()
    assert not learning.catching_up(db, user.id)
    learning.apply_rating(db, db.get(ReviewItem, item.id), 3)
    db.commit()
    assert not learning.catching_up(db, user.id)
    assert learning.catching_up(db, user.id, learning.utcnow() + timedelta(days=4))
    assert db.query(ReviewLog).count() == 1


def test_benchmark_essay_and_progress_extras(client):
    assert client.get("/api/v1/writing/benchmarks").json()["due"]
    assert client.post("/api/v1/writing/benchmarks", json={"prompt_id": PROMPT, "text": "too short"}).status_code == 422
    client.post("/api/v1/writing/benchmarks", json={"prompt_id": PROMPT, "text": "word " * 60}).raise_for_status()
    out = client.get("/api/v1/writing/benchmarks").json()
    assert not out["due"] and out["items"][0]["words"] == 60 and out["items"][0]["per_100_words"] is None
    assert out["prompt"]["id"] != PROMPT
    # AI is off in tests
    assert client.post(f"/api/v1/writing/benchmarks/{out['items'][0]['id']}/count").status_code == 409
    p = client.get("/api/v1/progress").json()
    assert p["streak_days"] == 0 and p["topics"]["covered"] == 0 and p["topics"]["total"] >= 12
