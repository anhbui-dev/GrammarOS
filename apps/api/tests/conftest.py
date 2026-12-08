import os

os.environ["DATABASE_URL"] = "postgresql+psycopg://grammaros:grammaros@localhost:5433/grammaros_test"
if not os.environ.get("RUN_EVAL"):  # tests never reach the network; only the gold-set run keeps the keys
    for name in ("GROQ_API_KEY", "GEMINI_API_KEY", "GEMINI_WEB_MODELS"):
        os.environ[name] = ""
os.environ["WEB_ORIGIN"] = "http://localhost:3000"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import auth  # noqa: E402
from app.content_ops import import_content  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402

EMAIL, PASSWORD = "a@test.dev", "test-pass-123"


@pytest.fixture()
def db():
    with engine.begin() as c:
        c.exec_driver_sql("DROP SCHEMA public CASCADE; CREATE SCHEMA public")
    Base.metadata.create_all(engine)
    with SessionLocal() as s:
        import_content(s)
        yield s


@pytest.fixture()
def client(db):
    from app.main import app

    auth.login_throttle.fails.clear()
    with TestClient(app) as c:
        r = c.post("/api/v1/auth/register", json={"email": EMAIL, "password": PASSWORD})
        assert r.status_code == 201, r.text
        yield c


@pytest.fixture()
def user(client, db):
    return auth.find_user(db, EMAIL)
