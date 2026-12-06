# Quy tắc cho AI agent (PRD mục 11, 28)

1. Chỉ gọi nhà cung cấp AI từ backend, qua `LLMClient` (`apps/api/app/ai.py`).
2. Chủ dự án là người học, không làm người duyệt nội dung (quyết định 2026-12-06). AI được soạn và publish nội dung, nhưng chỉ sau khi đã đối chiếu nguồn thật đọc được (ghi URL, `retrieved_at`), qua `content_ops check`, và ghi trung thực trong `reviewer_note` điều gì đã/chưa xác nhận được từ nguồn.
3. Endpoint trả đáp án phải từ chối nếu chưa có attempt.
4. Mọi phản hồi AI qua chuỗi kiểm chứng 23.4 trước khi lưu hoặc hiển thị.
5. Mọi hàm chấm và chuẩn hóa đáp án có unit test; mọi thay đổi DB có migration Alembic.
6. Không thêm dependency lớn hoặc đổi stack khi chưa được hỏi.
7. Chuỗi giao diện chỉ nằm trong `apps/web/src/messages/vi.ts`; style chỉ dùng token trong `apps/web/src/styles/tokens.css` (Tailwind đã tắt bảng màu, cỡ chữ, bo góc mặc định).
8. Làm UI: đọc mục 28 của `docs/PRD.md`, chạy `pnpm e2e` để chụp 390/1280 sáng/tối và rà checklist 28.9.
9. `apps/web` dùng Next.js 16: đọc `apps/web/node_modules/next/dist/docs/` trước khi dùng API của Next.
