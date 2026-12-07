from app.config import Settings


def test_database_url_uses_psycopg_driver():
    for url in ("postgres://u:p@h:5432/d", "postgresql://u:p@h:5432/d", "postgresql+psycopg://u:p@h:5432/d"):
        assert Settings(database_url=url).database_url == "postgresql+psycopg://u:p@h:5432/d"


def test_health_answers_get_and_head(client):
    assert client.get("/api/v1/health").json() == {"ok": True}
    assert client.head("/api/v1/health").status_code == 200
