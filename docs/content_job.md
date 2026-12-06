# Content job: viết bài cho đến khi đủ lộ trình

Job này soạn nội dung còn thiếu trong `content/roadmap.yaml` (ngữ pháp) và các chủ đề IELTS trong Kho ý tưởng.
Mỗi agent soạn **một file** theo brief dưới đây. Người điều phối (Claude) chạy `content_ops import`
sau mỗi file đạt chuẩn, nên bài mới tự xuất hiện trong app. Chạy lại job: bài nào trong lộ trình chưa có file
thì giao cho một agent với brief này.

## Brief chung cho một bài ngữ pháp

Repo: `D:\my_projects\GrammarOS` (Windows; Git Bash path `/d/my_projects/GrammarOS`).

1. Đọc trước:
   - `AGENTS.md` quy tắc 2: chỉ publish sau khi đã đọc nguồn thật.
   - `docs/PRD.md` mục 19.1 (Definition of Done), 19.4 (khối lượng bài tập), mục 8 (metadata nguồn).
   - Hai bài mẫu: `content/grammar/01_subject_verb_agreement.md` và `04_present_perfect_vs_past_simple.md`.
     Chép đúng cấu trúc front matter, section, bài tập và quy ước id.
   - `apps/api/app/content_ops.py` (lint_exercises, dod_problems) và `apps/api/app/grading.py`.
     Grader bỏ dấu chấm cuối câu, nên không bao giờ dùng riêng dấu câu làm đáp án.
   - `apps/api/app/taxonomy.py`: chỉ dùng error tag có trong file này.
2. Đọc lộ trình `content/roadmap.yaml` để biết bài đứng ở chặng nào và bài liền kề.
   Không dạy lại nội dung của bài khác đã có; dẫn sang bài đó nếu cần.
3. Nguồn (bắt buộc):
   - Dùng WebFetch để thật sự đọc ít nhất 2 nguồn mở: British Council LearnEnglish, Purdue OWL,
     trung tâm viết của các đại học, Manchester Academic Phrasebank.
   - URL đoán sai (404) thì tìm trang đúng bằng web search. Trang ngữ pháp Cambridge Dictionary trả 403, bỏ qua.
   - Không chép sách có bản quyền, kể cả "Cambridge Grammar for IELTS": sách chỉ được dùng để đối chiếu danh sách chủ đề.
   - Ghi nguồn đủ id, publisher, title, url, variety, `retrieved_at` = ngày chạy. Chỉ dùng lại một source id đã có
     khi trùng đúng URL đó.
   - Giải thích bằng tiếng Việt, theo lời của mình. Mọi quy tắc phải khớp nguồn.
   - `reviewer_note` ghi trung thực: điều gì nguồn đã xác nhận, điều gì là kiến thức chung chưa xác nhận.
     Không khẳng định ảnh hưởng tới band điểm IELTS.
   - Không đọc được nguồn nào thì để `review_status: draft` và báo lại.
4. Chất lượng:
   - Người học khoảng Band 5; ví dụ lấy từ đời sống, công việc và IELTS Task 1/2.
   - Lỗi hay gặp phải là lỗi người Việt thật sự mắc, kèm nguyên nhân từ tiếng Việt.
   - Tự làm và kiểm tra mọi đáp án. Liệt kê mọi đáp án hợp lý trong `accepted_answers`; tránh câu mơ hồ.
5. Kiểm tra:
   - Chạy `cd apps/api && PYTHONIOENCODING=utf-8 uv run python -m app.content_ops check`: file của mình phải
     "Đạt Definition of Done", không có dòng LỖI.
   - Chạy `uv run pytest -q tests/test_content_keys.py`: đáp án phải khớp grader.
   - Chỉ sửa file của mình. Không chạy import, không đụng DB, code app hay roadmap.yaml.
6. Báo cáo ngắn: đường dẫn file, review_status, các URL nguồn đã đọc thật, những gì reviewer_note ghi là
   chưa xác nhận, kết quả check.

## Brief chung cho một chủ đề Kho ý tưởng

1. Đọc trước:
   - `content/topics/01_education.yaml` và `02_technology.yaml` (mẫu).
   - `topic_lint` / `topic_dod` trong `apps/api/app/content_ops.py`.
   - PRD mục 6 (Knowledge Base), nếu có.
2. Nội dung:
   - Có 6 cụm ý, mỗi cụm đủ chuỗi lập luận: claim, explanation, mechanism, consequence, example,
     limitation, counterargument.
   - Mỗi cụm có essay_types, planning_frame (ít nhất 3 bước), ít nhất 3 collocation có ví dụ chứa đúng cụm đó,
     sentence_patterns, câu hỏi Writing/Speaking, và grammar_ids là id bài ngữ pháp đã có trong `content/grammar`.
   - Ý tưởng phải cân bằng hai phía. Ví dụ không bịa số liệu: nếu cần số liệu thì nói chung, không nêu con số.
3. Nguồn:
   - Đọc thật ít nhất 2 nguồn bằng WebFetch: một từ điển cho collocation (ví dụ Oxford Learner's Dictionaries,
     Longman, Macmillan) và một nguồn đáng tin về chủ đề (WHO, UN, OECD, BBC, Britannica…).
   - Ghi `reviewer_note` trung thực: collocation nào đã tra, điều gì chưa xác nhận.
4. Kiểm tra: `content_ops check` phải báo file "Đạt Definition of Done". Chỉ sửa file của mình, không chạy import.
