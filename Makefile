db:      ; docker compose up -d
api:     ; cd apps/api && uv run uvicorn app.main:app --reload --port 8000
web:     ; cd apps/web && pnpm dev
migrate: ; cd apps/api && uv run alembic upgrade head
content: ; cd apps/api && uv run python -m app.content_ops check && uv run python -m app.content_ops import
test:    ; cd apps/api && uv run pytest && cd ../web && pnpm test
