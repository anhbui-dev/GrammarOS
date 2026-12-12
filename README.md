# GrammarOS

Ứng dụng tự học ngữ pháp IELTS cá nhân. Đặc tả: [docs/PRD.md](docs/PRD.md) (v1.2). Bản này là **MVP 1: vòng học cốt lõi**.

## Mở ứng dụng

Bấm đúp `GrammarOS.cmd` (hoặc lối tắt GrammarOS trên Desktop). File này tự bật Docker và database, cập nhật dữ liệu, chạy API + web rồi mở http://localhost:3000. Lần đầu sẽ build web, mất vài phút.

## Chạy lần đầu (Windows, Git Bash hoặc PowerShell)

```bash
cp .env.example .env                       # rồi điền GROQ_API_KEY (miễn phí, console.groq.com)
docker compose up -d                       # Postgres ở cổng 5433
cd apps/api
uv sync
uv run alembic upgrade head
uv run python -m app.content_ops import     # nạp content/grammar/*.md
uv run uvicorn app.main:app --port 8000
# cửa sổ khác
cd apps/web && pnpm install && pnpm dev     # http://localhost:3000/register để tạo tài khoản
```

## Lệnh thường dùng

| Việc | Lệnh |
|---|---|
| Test backend (Postgres thật, DB `grammaros_test`) | `cd apps/api && uv run pytest` |
| Gold set AI (gọi provider thật, chậm, tốn quota) | `cd apps/api && uv run pytest -m eval -s` |
| Kiểm tra Definition of Done của nội dung | `cd apps/api && uv run python -m app.content_ops check` |
| Test frontend | `cd apps/web && pnpm test` |
| E2E + ảnh chụp 390/1280 sáng/tối (cần server đang chạy, ghi dữ liệu vào DB dev) | `cd apps/web && pnpm e2e` |
| Migration mới sau khi sửa `models.py` | `uv run alembic revision --autogenerate -m "..."` |

DB test: `docker exec grammaros-db-1 psql -U grammaros -c "CREATE DATABASE grammaros_test"` (một lần).

## AI

`LLMClient` (`apps/api/app/ai.py`) thử lần lượt: **ChatGPT** (tài khoản của chủ app, đăng nhập một lần qua `GET /api/v1/admin/chatgpt/login`, `apps/api/app/chatgpt_web.py`, `CHATGPT_MODELS`; bỏ qua nếu chưa đăng nhập), rồi **Groq** (`GROQ_MODELS`, mặc định `openai/gpt-oss-120b`, rồi `openai/gpt-oss-20b`), rồi **Gemini API** (`GEMINI_API_KEY`). ChatGPT đi qua endpoint Codex không chính thức: OpenAI đổi là hỏng (khi đó chuyển sang provider kế tiếp) và có thể vi phạm điều khoản, nên dùng tài khoản phụ. Đăng nhập: mở `/api/v1/admin/chatgpt/login` khi đã đăng nhập app, đăng nhập ChatGPT, trình duyệt báo lỗi `localhost:1455` thì copy URL đó gửi `POST /api/v1/admin/chatgpt/callback {"callback_url": ...}`; `GET /api/v1/admin/chatgpt` xem trạng thái, `DELETE` để đăng xuất. Token lưu trong bảng `chatgpt_auth` (Postgres), tự refresh. Không dùng provider trả phí nên không có trần chi phí; mỗi lời gọi vẫn được log vào `ai_call_logs`. Mọi phản hồi qua chuỗi kiểm chứng 23.4 (schema, enum tag, span có thật, `source_ids`/`rule_id` có trong context, `evidence_quote` là chuỗi con của context). Mọi provider đều lỗi thì bài tự viết chuyển sang tự đánh giá.

## Kho ý tưởng (MVP 2) và Viết (MVP 3)

- **Kho ý tưởng** (`/knowledge`): topic → cụm ý (claim, giải thích, cơ chế, hệ quả, ví dụ, giới hạn, phản biện), collocation, mẫu câu theo chức năng diễn đạt, liên kết sang grammar point và đề viết. Tìm theo từ khóa (cả nghĩa tiếng Việt), chức năng diễn đạt, dạng bài. Ý tưởng và collocation đã lưu vào quiz nhớ lại (FSRS riêng, không lẫn vào hàng ôn ngữ pháp). Nội dung ở `content/topics/*.yaml`.
- **Viết** (`/writing`): Task 1/Task 2 theo Academic/General ở Cài đặt, hoặc Paragraph Builder từ một cụm ý. 5 bước: phân tích đề → tự nghĩ ý (bí thì có câu hỏi gợi mở, rồi mới đến ý trong Kho) → dàn ý theo đoạn → viết (tự lưu) → phản hồi. Phản hồi ngữ pháp chỉ đánh dấu chỗ sai và lý do; gợi ý sửa chỉ mở sau khi người học tự sửa bài. Nhận xét theo 4 tiêu chí IELTS không bao giờ đưa điểm band (validator từ chối). Lỗi chắc chắn được lưu vào Sổ lỗi (`source_type=writing`) và thống kê qua các bài; cấu trúc dùng đúng trong bài viết là điều kiện để grammar point lên trạng thái "Vững". Đề ở `content/writing/prompts.yaml`, tiêu chí ở `content/writing/criteria.yaml`.
- `uv run python -m app.content_ops check` báo cả DoD của topic (>= 5 cụm ý, đủ chuỗi lập luận, >= 3 collocation có ví dụ...).

## Nội dung

`content/grammar/*.md`: YAML front-matter + các mục `## core_meaning`, `## form`, `## when_to_use`, `## when_not_to_use`, `## contrast`. Hai điểm hiện có là **bản nháp do AI soạn** (`review_status: draft`): cần đối chiếu nguồn cụ thể, ghi `retrieved_at`/`last_verified_at`, viết lại bằng lời của bạn rồi mới chuyển `published` (mục 19). Importer từ chối file `published` chưa đạt DoD.

## Đã làm / chưa làm

Đã có: vòng học cốt lõi (MVP 1), Kho ý tưởng (MVP 2), Viết (MVP 3), Từ vựng, bài test cuối chặng, chế độ học bù, bài viết mốc, nhắc ôn và sao lưu qua Telegram, đổi mật khẩu, AI soạn thêm tình huống đặt câu khi đã dùng hết, gold set 100 câu.

**Tài khoản:** tài khoản đăng ký đầu tiên là quản trị (duyệt đáp án AI đề xuất và báo cáo nội dung, vì các mục này dùng chung). Khi deploy ra ngoài, tạo tài khoản xong thì đặt `REGISTRATION_OPEN=false`. Đăng nhập sai 10 lần trong 15 phút từ một IP sẽ bị chặn tạm. `pnpm e2e` tự tạo tài khoản `e2e@grammaros.test`; nếu chạy trước khi bạn đăng ký thì tài khoản test sẽ thành quản trị, nên hãy đăng ký trước.

Không làm: Speaking (MVP 4). Chưa làm: quên mật khẩu, type sinh từ OpenAPI. Đo AI trên gold set: `RUN_EVAL=1 uv run pytest -m eval -s tests/test_gold_set.py` trong `apps/api` (xem thêm biến ở đầu file test).

## Bản trên web

- Web: Cloudflare Workers (`apps/web`, `NEXT_CF=1`, build trong Linux). API: Render, Docker (`apps/api/Dockerfile`, `render.yaml`). Database: Supabase. Web và app trên máy dùng **hai database riêng**.
- Nhắc ôn: worker `apps/cron` gọi `POST /api/v1/cron/tick` mỗi giờ. Cần `TELEGRAM_BOT_TOKEN` và `CRON_SECRET` trên Render, cùng secret `CRON_SECRET` của worker (`wrangler secret put CRON_SECRET -c ../cron/wrangler.jsonc`, chạy từ `apps/web`). Mỗi người điền chat ID ở Cài đặt.
- Sao lưu: file JSON gửi kèm tin nhắc (khôi phục ở Cài đặt); `GrammarOS.cmd` dump database local vào `backups/`.
