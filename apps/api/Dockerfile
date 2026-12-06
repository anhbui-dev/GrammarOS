# Build from the repo root so content/ is included: docker build -f apps/api/Dockerfile .
FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.11.2 /uv /bin/uv

# config.py finds the repo root three levels above app/, so keep the repo layout under /srv
WORKDIR /srv/apps/api
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_NO_DEV=1 PYTHONUNBUFFERED=1 PATH=/srv/apps/api/.venv/bin:$PATH
COPY apps/api/pyproject.toml apps/api/uv.lock ./
RUN uv sync --locked --no-install-project
COPY apps/api/ ./
COPY content/ /srv/content/

RUN useradd --create-home app
USER app
EXPOSE 8000
# Render sets PORT; migrations and the content import are idempotent, so they run on every start
CMD ["sh", "-c", "alembic upgrade head && python -m app.content_ops import && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
