# GrammarOS --- Personal IELTS Grammar & Knowledge System

> **Product concept / Product Requirements Document (PRD)**
>
> Phiên bản: 1.2 (bổ sung từ v1.1: tech stack, design system)\
> Định hướng: ứng dụng tự học cá nhân, ưu tiên IELTS Writing và
> Speaking\
> AI provider: DeepSeek API\
> Ngôn ngữ giải thích: Tiếng Việt; ví dụ và bài luyện: Tiếng Anh


> **Thay đổi ở v1.2:**
>
> -   Mục 11: chốt tech stack (Next.js, FastAPI, PostgreSQL, `py-fsrs`,
>     DeepSeek qua SDK kiểu OpenAI), cấu trúc repo, biến môi trường và
>     quy tắc cứng cho AI agent viết code.
> -   Mục 28: design system (hướng "vở bài tập được chữa"), token,
>     component, giọng văn giao diện, checklist tránh giao diện do AI sinh
>     ra, và prompt dùng cho AI agent làm UI.
> -   Kết luận chuyển thành mục 29.
>
> **Thay đổi ở v1.1** (các mục 1--17 giữ nguyên tinh thần, chỉ bổ sung
> ghi chú `v1.1`; mục 18--27 là nội dung mới):
>
> -   Mục 18: phạm vi, quy ước Anh/Mỹ, CEFR, các quyết định còn mở.
> -   Mục 19: quy trình sản xuất nội dung, Definition of Done, 10 grammar
>     point cho MVP 1.
> -   Mục 20: ma trận chấm bài, hint ladder, đáp án chấp nhận.
> -   Mục 21: error taxonomy, severity, certainty, định nghĩa lỗi lặp lại.
> -   Mục 22: review item, FSRS, state machine mastery, cách đo.
> -   Mục 23: tích hợp AI, validation, gold set, chi phí, prompt injection.
> -   Mục 24: Writing Task 1, cohesion, Speaking.
> -   Mục 25: onboarding, placement, nhắc ôn tập, backup.
> -   Mục 26: yêu cầu phi chức năng và tiêu chí chấp nhận định lượng.
> -   Mục 27: kế hoạch đánh giá hiệu quả bằng mốc đo bên ngoài.

------------------------------------------------------------------------

## 1. Product vision

GrammarOS không phải ứng dụng flashcard, cũng không phải một chatbot sửa
bài. Đây là một hệ thống học tập cá nhân giúp người học:

1.  **Hiểu sâu ngữ pháp**: hiểu ý nghĩa, chức năng, điều kiện sử dụng và
    khác biệt giữa những cấu trúc dễ nhầm.
2.  **Tự động hóa khả năng sử dụng**: chuyển kiến thức từ mức "biết quy
    tắc" sang khả năng chọn và tạo câu đúng trong thời gian ngắn.
3.  **Tích lũy kiến thức để diễn đạt**: xây dựng kho ý tưởng, lập luận,
    ví dụ, collocations và sentence patterns theo chủ đề IELTS.
4.  **Áp dụng ngay**: dùng ngữ pháp và knowledge base để viết câu, phát
    triển đoạn văn, viết essay và luyện Speaking.
5.  **Học nhanh nhưng có lưu giữ**: bài học ngắn, tập trung vào điểm
    yếu, có ôn tập thích ứng thay vì học dàn trải.

### North-star outcome

Người học nhìn thấy một ý tưởng và có thể nhanh chóng: - xác định quan
hệ ý nghĩa cần diễn đạt (thói quen, trải nghiệm, nguyên nhân, kết quả,
giả định, nhượng bộ...); - chọn cấu trúc phù hợp; - tạo câu chính xác,
tự nhiên; - phát triển câu thành lập luận có giải thích và ví dụ.

**Không tối ưu cho số lượng bài đã hoàn thành. Tối ưu cho khả năng tự
tạo câu đúng mà không cần nhìn gợi ý.**

------------------------------------------------------------------------

## 2. Người dùng mục tiêu và nguyên tắc thiết kế

### Primary user

-   Người học IELTS khoảng Band 5.0, mục tiêu Writing/Speaking Band 7+.
-   Có thể hiểu một số quy tắc nhưng khó gọi lại đúng lúc khi viết/nói.
-   Hay dịch từ tiếng Việt sang tiếng Anh, chậm tìm ý và thiếu vốn diễn
    đạt.
-   Thời gian học hạn chế; cần tiến bộ nhanh, có thứ tự ưu tiên.
-   Muốn nội dung đáng tin cậy, không muốn AI tự bịa quy tắc ngữ pháp.

### Learning principles

1.  **Test before teach**: kiểm tra ngắn trước bài học để phát hiện hiểu
    lầm.
2.  **Meaning before form**: hiểu mình muốn diễn đạt điều gì trước khi
    học công thức.
3.  **Contrastive learning**: đặt các cấu trúc dễ nhầm cạnh nhau.
4.  **Retrieval before review**: cố nhớ và tự tạo câu trước khi xem đáp
    án.
5.  **Interleaving**: trộn các cấu trúc gần nhau để luyện chọn đúng cấu
    trúc, không chỉ nhận diện.
6.  **Immediate application**: mỗi điểm ngữ pháp phải được dùng trong
    câu IELTS có ngữ cảnh.
7.  **Error-driven learning**: lỗi cá nhân quyết định nội dung ôn tập
    tiếp theo.
8.  **Short, focused sessions**: một phiên học nhỏ có mục tiêu rõ ràng,
    tránh bài giảng dài.
9.  **Evidence-based content**: quy tắc phải truy xuất được nguồn và
    phiên bản nội dung; AI không được tự làm nguồn kiến thức.

------------------------------------------------------------------------

## 3. Product pillars

### A. Grammar Academy --- học ngữ pháp có chiều sâu

Mỗi grammar point là một lesson có cấu trúc thống nhất:

1.  **Diagnostic** --- 3--5 câu hỏi ngắn để phát hiện kiến thức đã có.
2.  **Core meaning** --- giải thích bằng tiếng Việt: cấu trúc này diễn
    đạt ý nghĩa gì?
3.  **Form** --- công thức khẳng định, phủ định, nghi vấn và các biến
    thể quan trọng.
4.  **When to use** --- điều kiện sử dụng, ngữ cảnh phù hợp.
5.  **When NOT to use** --- trường hợp không dùng hoặc cách diễn đạt
    khác tự nhiên hơn.
6.  **Contrast** --- so sánh với cấu trúc dễ nhầm.
7.  **Examples in context** --- ví dụ đời sống, công việc và IELTS; mỗi
    ví dụ có giải thích vì sao dùng cấu trúc đó.
8.  **Common mistakes** --- lỗi phổ biến của người Việt, giải thích
    nguyên nhân và cách tự kiểm tra.
9.  **Guided practice** --- bài tập có gợi ý giảm dần.
10. **Production** --- tự viết câu mới theo tình huống, không có sẵn đáp
    án.
11. **Quick check** --- bài kiểm tra cuối bài.
12. **Spaced review** --- lịch ôn dựa trên mức độ ghi nhớ và lịch sử trả
    lời.

Một lesson không nên biến thành chương sách. Phần cốt lõi nên hoàn thành
trong khoảng 8--12 phút; bài luyện và ứng dụng có thể làm tiếp.

### B. Grammar Reflex Lab --- biến quy tắc thành phản xạ

Đây là phần quan trọng nhất, khác với quiz trắc nghiệm thông thường.

Các dạng luyện:

-   **Meaning → Structure**: đọc ý nghĩa/ngữ cảnh rồi tự chọn cấu trúc.
-   **Situation → Sentence**: đọc tình huống và tự viết một câu.
-   **Error spotting**: phát hiện và sửa lỗi trong câu.
-   **Minimal contrast**: chọn giữa hai cấu trúc gần nhau và giải thích
    khác biệt.
-   **Sentence transformation**: viết lại câu nhưng giữ nguyên ý nghĩa.
-   **Timed production**: tạo câu trong thời gian ngắn, sau đó mới xem
    phản hồi.
-   **Mixed grammar challenge**: trộn các điểm ngữ pháp đã học để buộc
    não tự quyết định.
-   **Speak it**: đọc câu thành tiếng hoặc trả lời prompt bằng cấu trúc
    mục tiêu.

Nguyên tắc: không cho người học nhìn tên bài hoặc tên cấu trúc trong một
số bài luyện. Nếu tiêu đề ghi "Present Perfect", người học có thể đoán
đáp án dựa vào nhãn thay vì hiểu ngữ cảnh.

> **v1.1:** cách chấm từng dạng bài, hint ladder và đáp án chấp nhận: xem mục 20.

### C. IELTS Knowledge Base --- kho kiến thức và ý tưởng

Mục tiêu là giúp người học có chất liệu để viết/nói, không học thuộc bài
mẫu.

Mỗi topic gồm:

-   **Core concepts**: những khái niệm nền tảng cần hiểu.
-   **Idea bank**: các luận điểm có thể triển khai theo nhiều hướng.
-   **Cause--effect chains**: nguyên nhân → cơ chế → hệ quả.
-   **Advantages / disadvantages**: lợi ích, mặt trái và điều kiện áp
    dụng.
-   **Examples**: ví dụ đời sống, xã hội hoặc tình huống giả định hợp
    lý.
-   **Counterarguments**: góc nhìn đối lập và cách phản biện.
-   **Vocabulary & collocations**: từ/cụm từ theo ngữ cảnh, có word
    family và grammar pattern.
-   **Sentence patterns**: cấu trúc câu hữu ích để diễn đạt ý.
-   **Source / confidence**: nguồn tham khảo, mức độ chắc chắn và ngày
    kiểm tra.

Ví dụ topic: **Technology**

  -----------------------------------------------------------------------
  Thành phần                          Ví dụ nội dung
  ----------------------------------- -----------------------------------
  Concept                             Automation

  Main idea                           Automation can improve workplace
                                      productivity

  Mechanism                           Repetitive tasks are handled by
                                      machines, allowing employees to
                                      focus on complex work

  Consequence                         Businesses may reduce operating
                                      costs and improve efficiency

  Limitation                          Some routine jobs may become less
                                      secure

  Collocations                        automate routine tasks; improve
                                      operational efficiency; displace
                                      low-skilled workers

  Sentence pattern                    By automating repetitive tasks,
                                      companies can allocate more
                                      resources to innovation.
  -----------------------------------------------------------------------

Mỗi ý tưởng phải có khả năng phát triển, không chỉ là một câu slogan.
Người học cần hiểu logic để tự điều chỉnh theo đề bài.

> **v1.1:** Task 1, Task 2 theo loại bài và Speaking: xem mục 24.

### D. Writing Studio --- học và thực hành viết

Không chỉ chấm bài; Writing Studio giúp xây dựng bài từ ý tưởng đến câu
hoàn chỉnh.

Luồng học:

1.  Chọn dạng bài và đề IELTS.
2.  Phân tích yêu cầu đề: topic, instruction, phạm vi câu hỏi.
3.  Brainstorm: tự đưa ra ý trước; AI chỉ gợi mở khi người học bí.
4.  Chọn lập trường và nhóm ý.
5.  Xây dựng paragraph plan: topic sentence → explanation →
    mechanism/detail → example → link-back.
6.  Viết từng câu hoặc từng đoạn.
7.  AI phản hồi theo từng câu và theo tiêu chí IELTS.
8.  Người học tự sửa trước khi xem bản gợi ý.
9.  Lưu lỗi, cấu trúc tốt và kiến thức còn thiếu vào hệ thống.

Các chế độ:

-   **Sentence Builder**: tạo câu từ một ý đơn giản; luyện mệnh đề, liên
    từ, thì, articles, agreement.
-   **Paragraph Builder**: triển khai một luận điểm thành đoạn.
-   **Essay Practice**: viết Task 1 hoặc Task 2.
-   **Rewrite with a target**: viết lại để luyện một điểm ngữ pháp cụ
    thể.
-   **Grammar-only review**: chỉ phân tích ngữ pháp, không viết lại toàn
    bài.
-   **Full IELTS review**: đánh giá Task Response/Achievement, Coherence
    & Cohesion, Lexical Resource, Grammatical Range & Accuracy.

Không được mặc định thay người học viết toàn bộ câu trả lời. Mặc định
phải yêu cầu người học thử trước, sau đó mới gợi ý và sửa.

### E. Personal Error Bank --- sổ lỗi cá nhân

Mỗi lỗi cần lưu:

-   Câu gốc của người học.
-   Câu đã sửa.
-   Loại lỗi: tense, aspect, articles, prepositions, S-V agreement,
    clause structure, word form, collocation...
-   Vì sao sai.
-   Quy tắc liên quan.
-   Một câu mới do người học tự tạo.
-   Số lần gặp lại.
-   Mức độ nghiêm trọng.
-   Trạng thái: mới / đang sửa / đã ổn định.

Dashboard phải trả lời được: - 5 lỗi lặp lại nhiều nhất là gì? - Điểm
ngữ pháp nào đang yếu? - Lỗi nào đã giảm? - Cấu trúc nào thường dùng sai
trong Writing? - Có thể tạo câu đúng với cấu trúc đó mà không cần gợi ý
không?

> **v1.1:** danh sách tag lỗi, severity, certainty và định nghĩa lỗi lặp lại: xem mục 21.

### F. Review & Retention --- ôn tập thông minh

Không dùng lịch ôn cứng giống nhau cho mọi kiến thức.

Mỗi item có trạng thái ghi nhớ. Lịch ôn điều chỉnh dựa trên: -
đúng/sai; - thời gian phản hồi; - có cần hint không; - độ tự tin; - khả
năng tạo câu mới; - lỗi có tái xuất hiện trong bài viết hay không.

Mỗi lần ôn có một trong bốn mức đánh giá: - Again: ôn lại sớm trong
phiên. - Hard: khoảng cách tăng ít. - Good: tăng khoảng cách. - Easy:
tăng khoảng cách nhiều hơn.

**v1.1:** dùng thư viện FSRS có sẵn với tham số mặc định ngay từ MVP 1
để tránh phải đổi thuật toán về sau; không tự viết bộ lập lịch. Đơn vị
được ôn, state machine và cách đo mastery: xem mục 22.

------------------------------------------------------------------------

## 4. Learning journey và cấu trúc một buổi học

### Daily learning session (khoảng 60--90 phút)

  ------------------------------------------------------------------------
  Hoạt động                               Thời lượng Mục tiêu
  --------------------- ---------------------------- ---------------------
  Adaptive review                            10 phút Gọi lại kiến thức cũ

  New grammar lesson                         15 phút Hiểu một điểm ngữ
                                                     pháp trọng tâm

  Reflex practice                            15 phút Chọn và tạo cấu trúc
                                                     không nhìn gợi ý

  Knowledge Base                         10--15 phút Nạp một topic/idea
                                                     cluster

  Writing application                    15--20 phút Dùng kiến thức để tạo
                                                     câu hoặc đoạn

  Error review                                5 phút Ghi lỗi và chọn mục
                                                     tiêu tiếp theo
  ------------------------------------------------------------------------

Nếu chỉ có 30 phút, app ưu tiên review lỗi lặp lại + một bài luyện tạo
câu + một ứng dụng ngắn.

### Learning loop

**Diagnose → Understand → Retrieve → Produce → Receive feedback →
Correct → Retrieve again → Apply in a new context**

Một điểm ngữ pháp chỉ được coi là "mastered" khi người học: - giải thích
đúng ý nghĩa cốt lõi; - chọn đúng trong câu hỏi không có nhãn gợi ý; -
tạo được câu mới; - dùng được trong đoạn Writing hoặc câu trả lời
Speaking; - vẫn làm đúng sau một khoảng thời gian.

Hoàn thành lesson không đồng nghĩa với mastered.

------------------------------------------------------------------------

## 5. Grammar curriculum --- thứ tự ưu tiên

Không nên dạy theo thứ tự ngữ pháp trong sách một cách máy móc. Ưu tiên
các điểm có tần suất sử dụng cao và tác động lớn đến độ chính xác.

### Phase 1 --- Sentence foundations

1.  Parts of speech và chức năng từ trong câu.
2.  Subject -- verb -- object -- complement.
3.  Cấu trúc câu đơn, câu ghép, câu phức.
4.  Subject--verb agreement.
5.  Articles: a/an/the/zero article.
6.  Countable và uncountable nouns.
7.  Pronouns và reference.
8.  Adjectives, adverbs và word order.
9.  Determiners và quantifiers *(v1.1)*.
10. Prepositions và dependent prepositions *(v1.1)*.
11. Word formation và word form *(v1.1)*.

### Phase 2 --- Verb system

1.  Present simple vs present continuous.
2.  Past simple vs past continuous.
3.  Present perfect vs past simple.
4.  Present perfect continuous.
5.  Past perfect.
6.  Future forms: will / be going to / present continuous.
7.  Future continuous và future perfect.
8.  Stative verbs.
9.  Tense consistency và time expressions.
10. Used to / would / be used to *(v1.1)*.
11. Reported speech *(v1.1)*.

### Phase 3 --- Complex sentences

1.  Independent và dependent clauses.
2.  Relative clauses: defining / non-defining.
3.  Noun clauses.
4.  Adverbial clauses.
5.  Conditionals: zero / first / second / third / mixed.
6.  Concession: although / even though / despite / in spite of.
7.  Cause and result: because / since / therefore / so / consequently.
8.  Purpose: so that / in order to.
9.  Comparison structures.
10. Result và degree: so...that, such...that, too / enough *(v1.1)*.
11. Linking và cohesive devices: dùng đúng chức năng, tránh máy móc *(v1.1)*.

### Phase 4 --- Advanced control for IELTS

1.  Passive voice và lựa chọn chủ động/bị động.
2.  Gerunds và infinitives.
3.  Participial clauses và reduced relative clauses.
4.  Modal verbs và degrees of certainty.
5.  Hedging: may, might, tend to, appear to...
6.  Cleft sentences và emphasis --- dùng có chọn lọc.
7.  Inversion --- nhận biết và sử dụng khi thực sự tự nhiên.
8.  Parallel structures.
9.  Punctuation và sentence boundaries.
10. Complex noun phrases và nominalisation --- tránh lạm dụng.
11. Ngôn ngữ riêng cho Task 1: trend, comparison, process, map *(v1.1, xem mục 24)*.

### Phase 5 --- Error clinic

Nội dung được tạo động từ Error Bank, ví dụ: - present perfect dùng sai
với mốc thời gian đã kết thúc; - thiếu hoặc thừa article; -
subject--verb agreement; - fragment/run-on sentences; - sai dạng động từ
sau giới từ; - dùng although cùng but; - sai cấu trúc sau suggest /
allow / enable / prevent; - lạm dụng câu phức khiến câu thiếu rõ ràng.

**Curriculum phải adaptive:** nếu diagnostic cho thấy người học đã nắm
một điểm thì rút ngắn hoặc bỏ qua; nếu có lỗi lặp lại thì tăng số lần
luyện.

------------------------------------------------------------------------

## 6. Knowledge Base curriculum --- topic map

Khởi đầu với các topic IELTS phổ biến:

1.  Education
2.  Technology
3.  Environment
4.  Work and Careers
5.  Health and Lifestyle
6.  Society and Family
7.  Government and Public Services
8.  Crime and Punishment
9.  Media and Advertising
10. Globalisation and Culture
11. Transport and Cities
12. Tourism
13. Economy and Consumerism
14. Science
15. Art and Entertainment

> **v1.1:** thêm **Task 1 language bank** (trend, comparison, process, map, letter) và nhóm chủ đề **Speaking** đời sống cá nhân; xem mục 24. Mỗi idea cluster Task 2 gắn `essay_types` và `planning_frame`.

Mỗi topic nên có 5--8 idea clusters. Một cluster nên gồm: - claim; -
explanation; - how/why mechanism; - example; -
limitation/counterargument; - useful collocations; - sentence
patterns; - câu hỏi Writing/Speaking có thể áp dụng.

Không biến knowledge base thành bộ bài mẫu để học thuộc. Tách rõ
**knowledge (điều cần hiểu)**, **idea (lập luận có thể phát triển)** và
**language (cách diễn đạt)**.

------------------------------------------------------------------------

## 7. AI tutor --- DeepSeek API

### AI responsibilities

DeepSeek được dùng để: - giải thích lại kiến thức theo trình độ người
học; - tạo câu hỏi luyện tập dựa trên một grammar point đã được xác
minh; - phân tích câu người học viết; - phân loại lỗi và đề xuất bài
ôn; - gợi mở ý tưởng theo từng bước; - giúp mở rộng idea thành paragraph
plan; - tạo prompt Speaking/Writing; - cá nhân hóa độ khó dựa trên lịch
sử học.

### AI must NOT

-   Tự tạo quy tắc ngữ pháp rồi trình bày như sự thật.
-   Tự tạo nguồn hoặc trích dẫn giả.
-   Đánh đồng câu ít phổ biến với câu sai.
-   Ép người học dùng cấu trúc phức tạp để "lên Band 7".
-   Viết toàn bộ bài mẫu trước khi người học thử, trừ khi người học chủ
    động yêu cầu.
-   Khẳng định một câu chỉ có một cách viết đúng khi thực tế có nhiều
    cách tự nhiên.
-   Chấm pronunciation từ văn bản.
-   Tự suy diễn band score chính xác từ một câu hoặc một đoạn ngắn.

### Grounded generation architecture

**Nguồn kiến thức có kiểm duyệt → Content database → Retrieval →
DeepSeek → Validation → User**

1.  Nội dung ngữ pháp được biên soạn/đối chiếu từ nguồn đáng tin cậy.
2.  Mỗi grammar point có ID, nội dung chuẩn, nguồn, URL, ngày kiểm tra
    và phiên bản.
3.  Khi người học hỏi, backend truy xuất các đoạn liên quan.
4.  DeepSeek chỉ được giải thích dựa trên context được cung cấp.
5.  AI phải trả lời theo schema JSON đã định nghĩa.
6.  Backend kiểm tra `source_ids` có thực sự tồn tại trong context hay
    không.
7.  Nếu không có đủ bằng chứng, AI phải nói chưa đủ dữ liệu và đề xuất
    mở nguồn tham khảo.

### Suggested AI output contract

``` json
{
  "answer": "Giải thích bằng tiếng Việt",
  "core_rule": "Quy tắc cốt lõi",
  "examples": [
    {
      "sentence": "Example sentence.",
      "why_it_works": "Giải thích chức năng của cấu trúc"
    }
  ],
  "common_errors": [
    {
      "incorrect": "Incorrect sentence.",
      "correct": "Correct sentence.",
      "explanation": "Lý do"
    }
  ],
  "practice": [
    {
      "type": "production",
      "prompt": "Describe a recent change in your life.",
      "target_skill": "present perfect"
    }
  ],
  "source_ids": ["grammar_present_perfect_001"],
  "confidence": "grounded"
}
```

Đây là schema minh họa; từng tác vụ nên có schema riêng, tránh một JSON
quá lớn cho mọi chức năng.

> **v1.1:** schema v2 có thêm `certainty`, `tag`, `severity`, `evidence_quote`; kiểm chứng `evidence_quote` là chuỗi con của context đã gửi; gold set, retry, prompt injection và ngân sách token: xem mục 23.

### Prompt design

Mỗi AI task cần: - role; - learner profile; - task objective; - verified
knowledge context; - learner error history có liên quan; - output
schema; - constraints; - examples of acceptable output.

Không gửi toàn bộ hồ sơ người học vào mọi request. Chỉ gửi context tối
thiểu cần thiết để tiết kiệm token và tránh nhiễu.

### AI task types

  Task                Input                            Output
  ------------------- -------------------------------- -----------------------------
  Explain grammar     grammar ID + learner level       Giải thích có căn cứ
  Generate exercise   grammar ID + difficulty          Bài tập và đáp án
  Evaluate sentence   câu người học + target grammar   Lỗi, lý do, sửa
  Brainstorm          IELTS prompt + topic knowledge   Gợi ý theo từng bước
  Build paragraph     idea outline + target grammar    Feedback theo câu
  Error diagnosis     câu + error history              Error tags và practice plan
  Review planner      mastery data                     Các mục cần ôn

------------------------------------------------------------------------

## 8. Official and trusted content sources

Nguyên tắc: **AI không phải nguồn kiến thức gốc.** AI chỉ là lớp giải
thích, luyện tập và cá nhân hóa.

### Primary grammar references

1.  **British Council LearnEnglish --- Grammar**
    -   https://learnenglish.britishcouncil.org/free-resources/grammar
    -   Có bài học theo trình độ A1--A2, B1--B2, C1 và grammar
        reference.
    -   Có thể dùng làm nguồn chính cho lesson và bài tập nền tảng.
2.  **Cambridge Dictionary --- English Grammar Today**
    -   https://dictionary.cambridge.org/grammar/british-grammar/
    -   Giải thích nhiều chủ điểm, ví dụ sử dụng thực tế, dựa trên
        Cambridge English Corpus.
    -   Phù hợp để đối chiếu cách dùng, đặc biệt các điểm dễ nhầm.
3.  **Purdue OWL --- Grammar**
    -   https://owl.purdue.edu/owl/general_writing/grammar/index.html
    -   Hữu ích cho ngữ pháp trong văn viết, articles, agreement,
        clauses, punctuation và sentence construction.

### IELTS assessment reference

4.  **British Council --- IELTS assessment criteria**
    -   https://takeielts.britishcouncil.org/en-gb/results/how-is-ielts-assessed
    -   Dùng để thiết kế tiêu chí phản hồi Writing/Speaking.
    -   Grammar chỉ là một phần của đánh giá; không được đồng nhất "dùng
        nhiều cấu trúc phức tạp" với band cao.

### Supplementary references (v1.1)

5.  **English Grammar Profile (Cambridge)** --- dùng để gán `cefr_level`
    cho grammar point: https://www.englishprofile.org
6.  **IELTS --- public band descriptors (Writing, Speaking)** --- đối
    chiếu rubric phản hồi và người chấm ngoài: https://ielts.org

Cần kiểm tra lại URL và điều khoản sử dụng của hai nguồn này trước khi
đưa vào quy trình.

### Content governance

Mỗi nội dung lưu: - `source_id` - `publisher` - `title` - `url` -
`retrieved_at` - `last_verified_at` - `content_version` -
`license_or_usage_note` - `review_status` - `reviewer_note`

Không scrape hoặc sao chép hàng loạt nội dung có bản quyền nếu điều
khoản nguồn không cho phép. Ưu tiên tự biên soạn lời giải thích, lưu
metadata và liên kết nguồn; chỉ lưu trích đoạn trong phạm vi được phép.
Kiểm tra điều khoản sử dụng trước khi đưa nội dung vào sản phẩm công
khai.

### Quality workflow

`Draft → Source check → Linguistic review → Exercise validation → Publish`

-   AI có thể tạo bản nháp, nhưng không tự publish kiến thức cốt lõi.
-   Câu hỏi phải có đáp án và giải thích được kiểm tra.
-   Câu có nhiều đáp án hợp lý phải ghi rõ các đáp án được chấp nhận.
-   Ghi nhận ngày cập nhật và lịch sử thay đổi.

------------------------------------------------------------------------

## 9. Progress and mastery dashboard

### Main dashboard

-   Today's learning plan.
-   Review due.
-   Current learning streak (chỉ là chỉ số phụ).
-   Grammar mastery by category.
-   Accuracy in unseen mixed questions.
-   Sentence production accuracy.
-   Repeated errors.
-   Writing grammar trend.
-   Topic knowledge coverage.

### Mastery score

Không nên tính mastery chỉ bằng số câu trắc nghiệm đúng. Có thể dùng
điểm tổng hợp ban đầu:

-   Understanding / explanation: 15%
-   Recognition in context: 20%
-   Retrieval without hints: 20%
-   Independent sentence production: 25%
-   Delayed retention: 20%

Điểm này là chỉ số nội bộ để điều phối học, không phải IELTS band score.
Sau khi có dữ liệu, cần hiệu chỉnh trọng số.

### Progress metrics

-   First-attempt accuracy.
-   Accuracy without hints.
-   Median response time.
-   Production error rate.
-   Recurring error rate.
-   Delayed review retention.
-   Number of target structures used correctly in original writing.

------------------------------------------------------------------------

## 10. UX / UI concept

### Navigation

1.  **Home** --- kế hoạch học hôm nay và tình trạng ôn tập.
2.  **Grammar** --- curriculum, lesson, grammar map.
3.  **Reflex Lab** --- luyện phản xạ tổng hợp.
4.  **Knowledge Base** --- topic, idea clusters, collocations.
5.  **Writing Studio** --- sentence, paragraph, essay.
6.  **My Errors** --- error bank và lịch sử sửa lỗi.
7.  **Progress** --- mastery và xu hướng tiến bộ.

### UX principles

-   Giao diện sạch, tập trung, không gamification quá mức.
-   Một màn hình chỉ có một mục tiêu học chính.
-   Ví dụ phải dễ đọc, phần giải thích có thể mở rộng khi cần.
-   Có nút "Why?" để hỏi sâu về một lựa chọn.
-   Có nút "Try again" trước khi hiển thị đáp án.
-   Hạn chế giải thích dài; cung cấp lớp thông tin: Quick rule → Deep
    explanation → Examples.
-   Luôn cho biết người học đang luyện khả năng nào.
-   Có chế độ tập trung 15/30/60 phút.

### Example lesson screen

**Present Perfect vs Past Simple**

-   Quick idea: Bạn đang nói về một trải nghiệm/kết quả có liên hệ hiện
    tại hay một sự kiện trong khoảng thời gian quá khứ đã kết thúc?
-   Compare: `I have worked here for three years.` /
    `I worked there for three years.`
-   Think: Người nói còn làm ở đó không? Ngữ cảnh đang nhìn từ hiện tại
    hay một giai đoạn quá khứ?
-   Practice: Tạo câu về công việc, học tập và một trải nghiệm gần đây.
-   Apply: Viết 3 câu về một thay đổi trong cuộc sống, không hiện tên
    cấu trúc.

> **v1.2:** design system, component và prompt giao diện cho AI agent: xem mục 28.

------------------------------------------------------------------------

## 11. Suggested technical architecture

### MVP-friendly architecture

> **v1.2:** stack đã được chốt ở phần "Tech stack chốt" bên dưới; danh sách này giữ lại làm bối cảnh.

-   **Frontend**: React / Next.js + TypeScript.
-   **UI**: Tailwind CSS + component library phù hợp.
-   **Backend**: Python FastAPI hoặc NestJS; chọn một stack để tránh
    tăng độ phức tạp.
-   **Database**: PostgreSQL.
-   **AI**: DeepSeek API qua backend.
-   **Retrieval**: PostgreSQL full-text search trước; thêm vector search
    khi corpus đủ lớn.
-   **Background jobs**: chỉ thêm khi cần xử lý tác vụ dài hoặc batch
    generation.
-   **Deployment**: frontend và backend deploy độc lập; secrets chỉ lưu
    phía server.

### Tech stack chốt (v1.2)

> Thay cho danh sách "MVP-friendly architecture" ở trên khi có khác
> biệt. Không ghi số phiên bản trong PRD: dùng bản ổn định hiện hành và
> khóa bằng lockfile (`uv.lock`, `pnpm-lock.yaml`).

  Lớp                 Lựa chọn                                  Ghi chú
  ------------------- ----------------------------------------- ---------------------------------
  Repo                Một monorepo, hai app                     `apps/web`, `apps/api`, `content`
  Frontend            Next.js (App Router) + TypeScript strict  Server component cho trang đọc;
                                                                client component cho bài luyện
  Styling             Tailwind CSS + CSS variables              Token ở mục 28; không dùng
                                                                theme mặc định của thư viện
  UI primitives       Radix UI (headless)                       Chỉ lấy hành vi (dialog,
                                                                popover, tabs); tự viết style
  Data fetching       TanStack Query                            Server state; ít client state
  API contract        OpenAPI từ FastAPI → `openapi-typescript`  Một nguồn sự thật cho type
  Backend             Python + FastAPI + Pydantic v2            Kiểu chặt, schema = hợp đồng
  ORM / migration     SQLAlchemy 2.0 + Alembic                  Mọi thay đổi DB qua migration
  Database            PostgreSQL                                Full-text search: `tsvector` +
                                                                `unaccent`; `pg_trgm` cho tìm
                                                                gần đúng (tiếng Việt có dấu)
  Spaced repetition   `py-fsrs`                                 Theo mục 22
  AI client           SDK `openai` trỏ tới base URL của         Qua `LLMClient` (mục 23.1)
                      DeepSeek
  Auth                Một người dùng, session cookie            Hash mật khẩu bằng argon2;
                      HttpOnly + SameSite                       kiểm tra Origin cho request ghi
  Tác vụ nền          Lập lịch trong tiến trình (APScheduler)   Nhắc ôn, backup; chưa cần queue
  Nhắc ôn tập         Telegram Bot API hoặc email (SMTP)        Mục 25.2
  Nội dung            Markdown + YAML front-matter trong git    CLI import và kiểm tra DoD
  Test backend        pytest, httpx, Postgres thật trong CI     Marker `eval` cho gold set,
                                                                không chạy mặc định (tốn chi phí)
  Test frontend       Vitest + Testing Library, Playwright      Playwright cả e2e lẫn chụp
                                                                màn hình kiểm tra giao diện
  Chất lượng code     ruff, mypy, eslint, prettier, pre-commit  CI bằng GitHub Actions
  Môi trường dev      Docker Compose (Postgres) + Makefile      `.env.example` đầy đủ
  Triển khai          Local trước; sau đó một container trên    Caddy làm HTTPS; `pg_dump` hằng
                      VPS hoặc PaaS                             ngày
  Quan sát            Log JSON có cấu trúc; Sentry là tùy chọn  Log lời gọi AI theo mục 23.5

**Lưu ý về DeepSeek (kiểm tra ngày 2026-12-06):**

-   Tài liệu hiện hành mô tả API theo định dạng OpenAI, dùng được bằng
    SDK `openai` đổi `base_url`.
-   JSON mode: đặt `response_format` là `json_object`, **phải có chữ
    "json" kèm ví dụ định dạng trong prompt**, đặt `max_tokens` đủ lớn.
-   Nếu đầu ra không phải JSON hợp lệ, API có thể trả `content` rỗng
    (toàn khoảng trắng) dù `finish_reason` là `stop`. `LLMClient` phải
    xem `content` rỗng là lỗi và retry theo mục 23.1.
-   Tên model đổi theo thời gian: để trong biến môi trường, không viết
    cứng trong code, và kiểm tra lại trước mỗi lần chốt (mục 23.1).

**Cấu trúc repo:**

``` text
grammaros/
  apps/
    web/                 # Next.js
      src/app/           # route
      src/components/    # component theo mục 28
      src/styles/tokens.css
      src/messages/vi.ts # toàn bộ chuỗi giao diện tiếng Việt
    api/                 # FastAPI
      app/
        grammar/ exercises/ learning/ knowledge/
        writing/ errors/ ai/ analytics/ content_ops/ evals/ notifications/
      alembic/
      tests/
  content/
    grammar/             # một file .md cho mỗi grammar point
    evals/gold_set.yaml
  docs/
    PRD.md  MVP1_BUILD_SPEC.md  DESIGN_SYSTEM.md
  AGENTS.md
  docker-compose.yml  Makefile  .env.example
```

**Biến môi trường tối thiểu:** `DATABASE_URL`, `LLM_BASE_URL`,
`LLM_API_KEY`, `LLM_MODEL_EXPLAIN`, `LLM_MODEL_GRADE`,
`LLM_DAILY_BUDGET`, `LLM_MONTHLY_BUDGET`, `SESSION_SECRET`,
`APP_PASSWORD_HASH`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`. Khóa chỉ
nằm ở server, không bao giờ vào frontend hoặc log.

**Quy ước API:** tiền tố `/api/v1`; lỗi theo `application/problem+json`;
thời gian lưu UTC (ISO 8601), hiển thị theo múi giờ người dùng; khóa
chính UUID; mọi danh sách có phân trang.

**Quy tắc cứng cho AI agent viết code:**

1.  Chỉ gọi nhà cung cấp AI từ backend, qua `LLMClient`.
2.  Không tự viết hoặc sửa nội dung ngữ pháp đã `published`; chỉ code
    importer, validator và UI.
3.  Endpoint trả đáp án phải từ chối nếu chưa có attempt (mục 26.2, tiêu
    chí 3).
4.  Mọi phản hồi AI phải qua chuỗi kiểm chứng ở mục 23.4 trước khi lưu
    hoặc hiển thị.
5.  Mọi hàm chấm và chuẩn hóa đáp án có unit test; mọi thay đổi DB có
    migration.
6.  Không thêm dependency lớn hoặc đổi stack khi chưa được hỏi.
7.  Chuỗi giao diện chỉ nằm trong `messages/vi.ts`; style chỉ dùng token
    ở mục 28, không viết màu hoặc kích thước tùy ý trong component.

### High-level components

``` text
Web / Mobile-friendly Frontend
          |
          v
Application API
  |       |        |
  v       v        v
Auth   Learning   Writing
       Engine     Engine
          |          |
          v          v
      PostgreSQL  Error Bank
          |
          v
   Content Retrieval
          |
          v
     DeepSeek API
          |
          v
 Output Validation
```

### Core backend modules

-   `grammar`: grammar points, lessons, examples, source links.
-   `exercises`: question bank, attempts, answer validation.
-   `learning`: learning sessions, mastery, review scheduling.
-   `knowledge`: topics, idea clusters, vocabulary and patterns.
-   `writing`: prompts, drafts, paragraphs, feedback.
-   `errors`: error taxonomy, user errors, recurrence.
-   `ai`: DeepSeek client, prompt templates, structured output
    validation.
-   `analytics`: progress metrics.
-   `content_ops` *(v1.1)*: import nội dung từ file, `review_status`, change log.
-   `evals` *(v1.1)*: gold set, chạy hồi quy khi đổi prompt/model.
-   `notifications` *(v1.1)*: nhắc ôn tập, tóm tắt tuần.

### Initial data model

  -----------------------------------------------------------------------
  Entity                              Important fields
  ----------------------------------- -----------------------------------
  User                                id, preferences, target, daily_time

  GrammarPoint                        id, title, level, category,
                                      core_meaning, form, usage

  GrammarSource                       id, publisher, url, retrieved_at,
                                      verified_at

  GrammarLesson                       id, grammar_point_id, sections,
                                      version, status

  Exercise                            id, grammar_point_id, type,
                                      difficulty, prompt, answer_key

  Attempt                             id, user_id, exercise_id, response,
                                      correctness, latency, hint_used

  Mastery                             user_id, grammar_point_id, score,
                                      state, next_review_at

  Topic                               id, name, description

  IdeaCluster                         id, topic_id, claim, explanation,
                                      mechanism, example, limitation

  LanguageItem                        id, topic_id, phrase, meaning,
                                      pattern, example

  WritingDraft                        id, user_id, task_type, prompt,
                                      content, created_at

  Feedback                            id, draft_id, criterion, issue,
                                      suggestion

  ErrorRecord                         id, user_id, source_text,
                                      corrected_text, error_tag,
                                      grammar_point_id

  LearningSession                     id, user_id, started_at,
                                      completed_at, session_summary
  -----------------------------------------------------------------------

Các bảng trên là mô hình khởi đầu, cần chuẩn hóa và bổ sung quan hệ,
indexes, audit fields khi triển khai.

**Entity bổ sung ở v1.1:**

-   `ReviewItem`: user_id, item_type, skill_id, facet, fsrs_state, due_at.
-   `ReviewLog`: item_id, rating, state_before, state_after, elapsed_ms,
    hint_level, grading_tier, reviewed_at.
-   `ErrorTag`: code, group, description, severity_default (enum đóng, mục 21).
-   `ErrorTagGrammarMap`: error_tag, grammar_point_id (nhiều -- nhiều).
-   `AcceptedAnswer` và `AcceptedAnswerCandidate`: exercise_id, text,
    status (mục 20).
-   `ContentChangeLog`: content_id, from_version, to_version, note, changed_at.
-   `AiCallLog`: task, model, tokens_in, tokens_out, latency_ms,
    validation_result, cost_estimate.
-   `GoldSetItem`: sentence, label, expected_tags, notes.
-   `BenchmarkEssay`: user_id, task_type, prompt, content, written_at,
    external_rating_notes (mục 27).
-   `Settings`: daily_minutes, reminder_time, ai_budget, spelling_variety.

------------------------------------------------------------------------

## 12. MVP scope --- xây đúng thứ tự

### MVP 1: Core learning loop

Mục tiêu: kiểm chứng người học có thực sự học và nhớ ngữ pháp tốt hơn
không.

Must-have: - Dashboard đơn giản. - Grammar curriculum và lesson. -
Diagnostic + guided practice + independent production. - Exercise engine
với ít nhất 5 loại bài. - Lưu attempt, lỗi và tiến độ. - Review queue. -
DeepSeek giải thích dựa trên verified content. - Error Bank cơ bản.

Không làm ở giai đoạn này: - App mobile native. - Voice recognition phức
tạp. - Essay scoring toàn diện. - Social/community. - Marketplace nội
dung. - AI tự sinh toàn bộ curriculum và tự publish.

> **v1.1:** MVP 1 giới hạn **8--10 grammar point** (danh sách ở mục
> 19.3). Chấm bài theo ma trận mục 20, lập lịch bằng FSRS (mục 22). Cần
> onboarding và placement (mục 25). Writing Task 1 và Speaking nằm ở các
> giai đoạn sau theo mục 24.

### MVP 2: Knowledge Base

-   Topic map.
-   Idea clusters.
-   Collocations và sentence patterns.
-   Tìm kiếm theo topic/ý tưởng/chức năng diễn đạt.
-   Lưu mục yêu thích.
-   Quiz active recall cho idea và collocations.
-   Liên kết idea với grammar point và bài Writing.

### MVP 3: Writing Studio

-   IELTS Task 1/Task 2.
-   Brainstorm có kiểm soát.
-   Paragraph builder.
-   Grammar-only feedback.
-   Full rubric feedback.
-   Error extraction tự động.
-   Theo dõi lỗi qua nhiều bài viết.

### MVP 4: Advanced personalization

-   Adaptive curriculum.
-   FSRS hoặc scheduling nâng cao.
-   Mixed grammar generation.
-   Speaking application.
-   Voice input và speech feedback nếu có nhu cầu.
-   Phân tích xu hướng lỗi dài hạn.

------------------------------------------------------------------------

## 13. Acceptance criteria cho MVP

MVP chỉ được coi là đạt khi:

1.  Người học mở một grammar lesson và thấy nguồn tham khảo rõ ràng.
2.  Mỗi lesson có giải thích, ví dụ, lỗi thường gặp và bài luyện.
3.  Người học phải tự trả lời trước khi xem lời giải.
4.  Hệ thống lưu được câu trả lời và lịch sử lỗi.
5.  Hệ thống tạo được review queue từ dữ liệu thực.
6.  AI không thể tự gắn nguồn không tồn tại.
7.  AI phân biệt được lỗi chắc chắn, cách diễn đạt chưa tự nhiên và
    trường hợp cần thêm ngữ cảnh.
8.  Người học có thể viết câu mới và nhận phản hồi theo target grammar.
9.  Có thể xem lại lỗi cũ và làm một câu tương tự trong ngữ cảnh mới.
10. Có thể xuất dữ liệu học tập cá nhân để backup.

> **v1.1:** cách kiểm chứng định lượng cho từng tiêu chí và các tiêu chí
> bổ sung 11--16 nằm ở mục 26.

------------------------------------------------------------------------

## 14. Risks and safeguards

  -----------------------------------------------------------------------
  Risk                                Safeguard
  ----------------------------------- -----------------------------------
  AI giải thích sai grammar           Retrieval từ nội dung đã kiểm
                                      duyệt; source IDs; validation

  Bài tập có nhiều đáp án nhưng chấm  Chấp nhận đáp án thay thế; review
  cứng                                thủ công các trường hợp mơ hồ

  Người học lệ thuộc AI sửa câu       Bắt buộc self-attempt và
                                      self-correction trước

  Học nhiều nhưng không dùng được     Tăng production và delayed
                                      retrieval

  Knowledge Base biến thành học thuộc Yêu cầu giải thích, biến đổi và áp
                                      dụng ý tưởng

  Lạm dụng complex structures         Ưu tiên clarity, accuracy và
                                      naturalness

  Tốn token DeepSeek                  Cache nội dung tĩnh; prompt ngắn;
                                      chỉ gửi context liên quan

  Rò rỉ API key                       Chỉ gọi DeepSeek từ backend;
                                      secrets không đưa xuống frontend

  Nội dung nguồn có bản quyền         Lưu metadata/link; tự biên soạn;
                                      tuân thủ điều khoản sử dụng
  -----------------------------------------------------------------------

**Rủi ro bổ sung ở v1.1:**

-   *Nội dung là nút thắt:* quy trình và Definition of Done ở mục 19;
    giảm MVP 1 xuống 8--10 grammar point.
-   *AI báo sai trên câu đúng (false positive):* gold set và ngưỡng đạt
    ở mục 23.6; `unclear` không bị tính là sai.
-   *Prompt injection qua bài viết:* mục 23.9.
-   *Dữ liệu bài viết gửi ra bên ngoài:* mục 23.2; cho phép tắt AI.
-   *Không bám lịch ôn:* nhắc ôn tập và chế độ catch-up ở mục 25.
-   *Phụ thuộc một nhà cung cấp AI:* lớp `LLMClient` ở mục 23.1.
-   *Không biết có tiến bộ thật hay không:* mốc đo bên ngoài ở mục 27.
-   *Mất dữ liệu:* sao lưu, xuất/nhập và thử khôi phục ở mục 25.3.

------------------------------------------------------------------------

## 15. Recommended implementation roadmap

### Week 1 --- Foundation

-   Chốt taxonomy grammar.
-   Thiết kế schema và content format.
-   Xây frontend shell, backend, database; `tokens.css` và `AnnotatedSentence` theo mục 28.
-   Import 8--10 grammar points đầu tiên đã kiểm duyệt (mục 19).

### Week 2 --- Lesson engine

-   Lesson viewer.
-   Diagnostic và exercise engine.
-   Answer checking.
-   Attempt history.

### Week 3 --- Learning engine

-   Mastery state.
-   Review scheduling đơn giản.
-   Error Bank.
-   Dashboard tiến độ.

### Week 4 --- DeepSeek integration

-   Prompt templates.
-   Grounded explanation.
-   Sentence evaluation.
-   Structured output validation.
-   Logging token usage và lỗi API.

### Week 5 --- Knowledge Base

-   Topic/idea structure.
-   Search.
-   Collocations và sentence patterns.
-   Link idea với grammar.

### Week 6 --- Writing Studio beta

-   Sentence Builder.
-   Paragraph Builder.
-   Grammar-only feedback.
-   Lưu draft và error extraction.

Đây là roadmap tham khảo cho một bản beta cá nhân; thời gian thực tế phụ
thuộc vào lượng nội dung cần biên soạn và mức độ hoàn thiện UI.

### Roadmap điều chỉnh (v1.1)

Biên soạn nội dung chạy **song song** với code, không dồn vào một tuần;
thứ tự Knowledge Base và Writing Studio dời sau giai đoạn dùng thật MVP 1.

  Giai đoạn   Kỹ thuật                                  Nội dung
  ----------- ----------------------------------------- ------------------------
  Week 0      Chốt quyết định mục 18.5, taxonomy        Baseline essay (mục 27),
              grammar và error, định dạng nội dung      template nội dung, gold
                                                        set ban đầu
  Week 1      Khung frontend/backend, DB, importer      Publish 3 grammar point
  Week 2      Lesson viewer, exercise engine, chấm      Thêm 3 điểm (tổng 6)
              T1/T2, attempt history
  Week 3      FSRS, mastery state machine, Error Bank,  Thêm 2 điểm (tổng 8)
              dashboard
  Week 4      DeepSeek qua `LLMClient`, validation,     Điểm 9--10
              chạy gold set lần 1
  Week 5      Reflex Lab: production T3, onboarding,    Hoàn thiện nội dung
              placement, nhắc ôn tập, backup            còn thiếu
  Week 6--7   **Dùng thật MVP 1** hằng ngày, sửa lỗi,   Bổ sung bài tập theo
              theo dõi chỉ số                           lỗi thực tế
  Week 8      **Cổng quyết định** (mục 27.5)            Checkpoint 1 theo mục 27

Chỉ bắt đầu MVP 2 (Knowledge Base) khi vượt cổng quyết định ở Week 8.

------------------------------------------------------------------------

## 16. Một số quyết định sản phẩm quan trọng

### Decision 1: Không lấy chatbot làm trung tâm

Chatbot chỉ là một công cụ trong lesson và writing workflow. Trung tâm
phải là curriculum, bài luyện, lịch ôn, knowledge base và dữ liệu tiến
bộ.

### Decision 2: Grammar content phải tách khỏi AI

Nội dung chuẩn nằm trong database, có source metadata và version.
DeepSeek chỉ diễn giải hoặc tạo bài luyện từ nội dung đó.

### Decision 3: Tách recognition khỏi production

Chọn đáp án đúng chưa chứng minh người học có thể tự dùng cấu trúc. Cần
đo riêng: - nhận diện; - lựa chọn; - tạo câu; - áp dụng trong bài
viết/nói; - ghi nhớ sau trì hoãn.

### Decision 4: Knowledge Base phải là hệ thống lập luận

Không chỉ lưu từ vựng. Cần lưu quan hệ giữa claim, reason, mechanism,
consequence, example và counterargument.

### Decision 5: Không dạy "càng phức tạp càng tốt"

Mục tiêu Band 7+ là sử dụng đa dạng cấu trúc với khả năng kiểm soát tốt,
tạo câu chính xác và tự nhiên. Câu đơn giản nhưng chính xác vẫn rất cần
thiết.

### Decision 6: Chấm theo tầng, ưu tiên luật cố định

Bài nào chấm được bằng đáp án và danh sách đáp án chấp nhận thì không
dùng AI. AI dùng cho bài mở và luôn có `certainty`; kết quả `unclear`
không bị tính là sai (mục 20).

### Decision 7: Bắt đầu với một người dùng

MVP là ứng dụng cá nhân. Giữ `user_id` trong schema nhưng không làm hạ
tầng nhiều người dùng (mục 18.1).

### Decision 8: Đo hiệu quả bằng mốc bên ngoài

Số liệu trong app không thay thế việc chấm bài viết thật bởi người chấm
bên ngoài ở các mốc 0, 4 và 8 tuần (mục 27).

------------------------------------------------------------------------

## 17. Product success metrics

Sau 2--4 tuần sử dụng, đánh giá bằng: - tỷ lệ đúng ở bài mixed grammar
không có nhãn; - tỷ lệ tạo câu đúng không dùng hint; - tỷ lệ lỗi cũ tái
xuất hiện; - khả năng nhớ sau 7 ngày; - số cấu trúc được dùng đúng trong
Writing độc lập; - thời gian cần để tạo câu; - mức độ người học tự phát
hiện và tự sửa lỗi.

Không dùng streak, số lesson hoàn thành hoặc số token AI làm chỉ số
thành công chính.

> **v1.1:** thêm mốc đo bên ngoài, so sánh tag đã học và chưa học, và quy tắc ra quyết định đặt trước: xem mục 27.

------------------------------------------------------------------------

## 18. Phạm vi, giả định và các quyết định cần chốt

> Mục này được thêm ở v1.1 để khóa phạm vi trước khi viết code.

### 18.1 Mô hình người dùng

-   MVP là **ứng dụng cá nhân cho một người dùng**. Không làm đăng ký
    công khai, phân quyền, billing hay multi-tenant.
-   Vẫn giữ `user_id` trong schema để sau này mở rộng mà không phải
    migrate lớn.
-   Xác thực tối thiểu: chạy local hoặc đặt sau một lớp đăng nhập đơn
    giản (một tài khoản, mật khẩu mạnh / magic link). Không tự viết hệ
    thống auth phức tạp.

### 18.2 Phạm vi kỹ năng IELTS

  Kỹ năng            Trạng thái       Ghi chú
  ------------------ ---------------- -----------------------------------------
  Writing Task 2     Trong phạm vi    Ưu tiên trước: Task 2 có trọng số xấp xỉ
                                      gấp đôi Task 1 trong điểm Writing.
  Writing Task 1     Trong phạm vi    Cần chọn Academic hoặc General Training
                                      (xem 18.5). Chi tiết ở mục 24.
  Speaking           Giai đoạn sau    Chỉ hỗ trợ ngữ pháp và từ vựng trên văn
                                      bản/transcript (MVP 4). Không đánh giá
                                      pronunciation hay fluency thật.
  Reading, Listening Ngoài phạm vi    Không làm trong các phiên bản này.

### 18.3 Quy ước ngôn ngữ

-   **Mặc định British English** cho nội dung, ví dụ và đáp án (khớp với
    British Council và Cambridge). Chính tả Mỹ vẫn được chấp nhận khi
    chấm; không trừ điểm vì Anh/Mỹ.
-   Bài viết nên nhất quán một quy ước; hệ thống chỉ **gợi ý** khi trộn
    lẫn, không coi là lỗi ngữ pháp.
-   Mỗi nguồn lưu thêm trường `variety` (`en-GB` / `en-US` / `neutral`).
    Purdue OWL thiên Mỹ, nên khi đối chiếu cần ghi rõ phần nào khác biệt
    vùng miền.
-   Giải thích bằng tiếng Việt; thuật ngữ ngữ pháp giữ tiếng Anh kèm
    nghĩa Việt lần đầu xuất hiện.

### 18.4 Gán level cho grammar point

-   Mỗi `GrammarPoint` có `cefr_level` (A2 → C1) để sắp xếp và để hiểu
    mức khó. Có thể tham chiếu English Grammar Profile (Cambridge).
-   Ánh xạ giữa CEFR và band IELTS chỉ mang tính **tương đối, để định
    hướng**, không dùng để dự đoán điểm.
-   Với người học Band 5.0 (xấp xỉ B1), các điểm B1--B2 là trọng tâm;
    C1 chỉ học khi nền đã ổn và thật sự cần cho diễn đạt.

### 18.5 Các quyết định còn mở (cần điền trước Week 1)

  Quyết định                    Lựa chọn                       Mặc định đề xuất
  ----------------------------- ------------------------------ -----------------------
  IELTS Academic hay General?   Academic / General Training    Cần người học chọn
  Backend stack                 FastAPI / NestJS               Đã chốt: FastAPI
                                                               (mục 11)
  Hosting                       Local / VPS / PaaS             Local trước, deploy
                                                               sau khi dùng ổn
  Thời gian học mỗi ngày        15 / 30 / 60 phút              Cần người học chọn
  Ngân sách AI mỗi tháng        Số tiền cụ thể                 Đặt trần cứng, xem
                                                               mục 23.5
  Ngày thi dự kiến (nếu có)     Ngày / chưa xác định           Ảnh hưởng thứ tự ưu
                                                               tiên
  Kênh nhắc ôn tập              Email / Telegram / PWA push    Telegram hoặc email

------------------------------------------------------------------------

## 19. Quy trình sản xuất nội dung

> Nội dung là nút thắt thật của dự án. Mục này biến bước "Linguistic
> review" trong mục 8 thành quy trình một người làm được.

### 19.1 Definition of Done cho một grammar point

Một grammar point chỉ được `published` khi đủ tất cả:

-   [ ] Có `core_meaning`, `form`, `when_to_use`, `when_not_to_use`.
-   [ ] Có ít nhất **2 nguồn** đối chiếu, mỗi nguồn có metadata đầy đủ
        (mục 8).
-   [ ] Lời giải thích do chính người học/biên soạn **viết lại bằng lời
        của mình**, không dán nguyên văn từ nguồn.
-   [ ] Có ít nhất **6 ví dụ** (đời sống, công việc, IELTS), mỗi ví dụ có
        `why_it_works`.
-   [ ] Có ít nhất **5 lỗi thường gặp** của người Việt (kèm nguyên nhân).
-   [ ] Có **contrast** với cấu trúc dễ nhầm.
-   [ ] Bộ bài tập tối thiểu đạt chuẩn ở 19.4, đã tự làm thử.
-   [ ] Mọi câu có nhiều đáp án hợp lý đã khai báo `accepted_answers`.
-   [ ] Đã gắn `error_tags` liên quan (mục 21) và `cefr_level`.
-   [ ] `review_status = published`, có `content_version` và ngày kiểm
        tra.

### 19.2 Quy trình thực tế cho một người

`Draft (AI) → Source check → Rewrite → Cross-check (AI reviewer) → Human approve → Exercise validation → Publish`

1.  **Draft (AI):** cho DeepSeek (hoặc công cụ khác) tạo bản nháp từ
    outline của bạn. Bản nháp chưa có giá trị là nguồn.
2.  **Source check:** đối chiếu với ít nhất 2 nguồn ở mục 8; ghi lại URL,
    ngày truy cập, `variety`.
3.  **Rewrite:** viết lại phần giải thích bằng lời của bạn, giữ ý nghĩa
    chính xác.
4.  **Cross-check (AI reviewer):** dùng một prompt khác, đóng vai
    reviewer, chỉ để tìm điểm mâu thuẫn với nguồn hoặc ví dụ nghi vấn.
    Kết quả chỉ là gợi ý để bạn kiểm tra lại.
5.  **Human approve:** bạn duyệt cuối; ghi `reviewer_note`.
6.  **Exercise validation:** tự làm thử toàn bộ bài tập; kiểm tra mọi
    đáp án và giải thích (xem 23.8).
7.  **Publish:** chuyển `review_status = published`.

Trạng thái `review_status`: `draft` → `source_checked` → `reviewed` →
`published` → `needs_update`.

### 19.3 Danh sách grammar point cho MVP 1 (8--10 điểm)

Chọn các điểm có tần suất cao và hay sai ở người Việt. Thứ tự có thể
đổi sau placement test (mục 25).

1.  Subject--verb agreement
2.  Articles: a/an/the/zero article
3.  Countable và uncountable nouns
4.  Present perfect vs past simple
5.  Tense consistency và time expressions
6.  Relative clauses (defining / non-defining)
7.  Concession: although / even though / despite / in spite of
8.  Cause and result: because / since / so / therefore / consequently
9.  Conditionals: first và second
10. Sentence boundaries: fragment, run-on, comma splice

Bộ thứ hai (sau khi MVP 1 chạy ổn): passive voice, gerunds/infinitives,
prepositions và dependent prepositions, comparison, hedging, linking
devices.

### 19.4 Khối lượng tối thiểu cho mỗi grammar point

  Thành phần                       Tối thiểu    Ghi chú
  ------------------------------ ------------ ---------------------------------
  Diagnostic                       3--5 câu     Không ghi tên cấu trúc
  Recognition / contrast             6 câu      Trắc nghiệm, minimal contrast
  Error spotting và sửa              6 câu      Có `accepted_answers`
  Gap-fill / transformation          4 câu      Có biến thể đáp án
  Production prompt                  4 prompt   Tình huống khác nhau, không
                                                gợi ý cấu trúc
  Ví dụ trong lesson                 6 câu      Có `why_it_works`
  Lỗi thường gặp                     5 lỗi      Có nguyên nhân từ tiếng Việt

Tổng khoảng **20 bài tập + 4 production prompt** cho mỗi điểm.

> Ước lượng công sức: với AI hỗ trợ nháp, một grammar point đạt chuẩn có
> thể tốn khoảng 3--5 giờ. Đây là ước tính khởi đầu; hãy đo thời gian
> thực tế ở 1--2 điểm đầu rồi hiệu chỉnh lộ trình. Với 10 điểm, khối
> lượng biên soạn khoảng 30--50 giờ.

### 19.5 Content as code

-   Lưu nội dung dạng file (Markdown + YAML front-matter) trong git để
    có lịch sử thay đổi và review dễ dàng; script import đưa vào
    PostgreSQL.
-   Mỗi lần sửa nội dung đã `published` phải tăng `content_version` và
    ghi vào `ContentChangeLog`.

Ví dụ front-matter:

``` yaml
id: grammar_present_perfect_vs_past_simple_001
title: Present perfect vs past simple
category: verb_system
cefr_level: B1
variety: en-GB
source_ids: [bc_pp_001, cam_pp_002]
error_tags: [ASPECT_PP, TENSE_CHOICE]
review_status: reviewed
content_version: 1
last_verified_at: 2026-12-01
```

### 19.6 Bảo trì nội dung

-   Kiểm tra lại nguồn định kỳ (đề xuất mỗi 6 tháng) và khi người học báo
    nội dung sai.
-   Nội dung nào có nguồn thay đổi hoặc bị báo lỗi chuyển sang
    `needs_update` và tạm ẩn khỏi bài học mới.
-   Nút **"Report content issue"** trong lesson/bài tập ghi vào hàng đợi
    review.

------------------------------------------------------------------------

## 20. Ma trận chấm bài (Grading matrix)

> Quyết định bài nào chấm bằng luật cố định, bài nào cần AI. Ảnh hưởng
> trực tiếp đến độ tin cậy, chi phí và độ trễ.

### 20.1 Ba tầng chấm

-   **T1 --- Deterministic:** so khớp với đáp án và danh sách đáp án chấp
    nhận. Nhanh, miễn phí, đáng tin cậy.
-   **T2 --- Rule + AI hỗ trợ:** kiểm tra bằng luật (vị trí lỗi, cấu trúc
    bắt buộc), AI chỉ dùng khi không khớp danh sách.
-   **T3 --- AI evaluation:** AI chấm theo rubric và schema cố định, có
    `certainty`; kết quả được log để review.

### 20.2 Bảng theo loại bài

  Loại bài                   Tầng   Cách chấm                       Đáp án chấp nhận
  -------------------------- ------ ------------------------------- ---------------------------
  Meaning → Structure        T1     So khớp lựa chọn đúng           Một đáp án, giải thích
  (trắc nghiệm)                                                     kèm theo
  Minimal contrast           T1     So khớp lựa chọn; phần giải     Một hoặc nhiều đáp án
                                    thích là tự đánh giá ở MVP 1    được khai báo
  Gap-fill / cloze           T1     So khớp sau chuẩn hóa           Danh sách biến thể (co
                                                                    từ, Anh/Mỹ)
  Error spotting (xác định)  T1     So khớp vị trí/đoạn sai         Khoảng vị trí chấp nhận
  Error spotting (sửa)       T2     So với danh sách sửa đúng; nếu  `accepted_corrections`;
                                    không khớp, AI kiểm tra "đúng   câu mới đúng thì vào
                                    ngữ pháp và giữ nghĩa?"         hàng đợi duyệt
  Sentence transformation    T2     Danh sách đáp án + kiểm tra     `accepted_answers` +
                                    cấu trúc bắt buộc (luật);       `required_pattern`
                                    AI là phương án dự phòng
  Situation → Sentence       T3     AI chấm: dùng đúng target?      Không có đáp án cố định
                                    đúng ngữ pháp? hợp ngữ cảnh?
  Timed production           T3     Như trên + ghi `latency`; xem   Không có đáp án cố định
                                    phản hồi sau khi hết giờ
  Mixed grammar challenge    T1/T2  Tùy loại câu thành phần         Theo từng câu
  Speak it (transcript)      T3     Chỉ chấm ngữ pháp/từ vựng trên  Không chấm pronunciation
                                    văn bản (MVP 4)

### 20.3 Kết quả chấm chuẩn

Mỗi lần chấm trả về một trong bốn trạng thái:

-   `correct` --- đúng, trùng đáp án chuẩn.
-   `correct_alt` --- đúng, theo đáp án thay thế hoặc AI xác nhận hợp lý.
-   `incorrect` --- sai chắc chắn.
-   `unclear` --- chưa đủ chắc (cần ngữ cảnh hoặc AI không chắc).

Quy tắc: kết quả `unclear` **không bị tính là sai** trong mastery. Hệ
thống hiển thị "chưa chắc chắn", cho người học tự đánh giá và gắn nhãn
để review sau.

### 20.4 Chuẩn hóa đáp án

Trước khi so khớp: bỏ khoảng trắng thừa, chuẩn hóa dấu nháy cong/thẳng,
không phân biệt hoa thường (trừ khi bài kiểm tra viết hoa), mở rộng/rút
gọn co từ (`it's` / `it is`), chấp nhận biến thể Anh/Mỹ, bỏ dấu câu
cuối câu nếu không phải mục tiêu của bài.

### 20.5 Hint ladder

  Mức   Nội dung gợi ý                           Ảnh hưởng điểm ôn tập
  ----- ---------------------------------------- --------------------------
  0     Không gợi ý                              Cho phép rating đầy đủ
  1     Nhắc ngữ cảnh/ý nghĩa cần diễn đạt       Rating tối đa `Good`
  2     Nhắc quy tắc cốt lõi                     Rating tối đa `Hard`
  3     Hiện câu mẫu                             Rating `Again`

Mọi bài phải cho người học **thử trước**; API từ chối trả đáp án nếu
chưa có attempt (xem mục 26).

### 20.6 Hàng đợi duyệt đáp án

Câu của người học được AI cho là đúng nhưng không nằm trong danh sách
đáp án sẽ lưu vào `accepted_answer_candidates`. Bạn duyệt định kỳ: chấp
nhận (thêm vào danh sách) hoặc từ chối (giữ là sai). Đây cũng là nguồn bổ
sung cho gold set (mục 23.6).

------------------------------------------------------------------------

## 21. Error taxonomy

> Cả Error Bank và dashboard dựa vào `error_tag`. Danh sách là
> **enum đóng**; AI chỉ được chọn tag trong danh sách. Nếu không khớp
> dùng `OTHER` kèm ghi chú để review.

### 21.1 Danh sách tag ban đầu

  Nhóm       Tag               Mô tả                              Liên kết bài học
  ---------- ----------------- ---------------------------------- ------------------
  Articles   `ART_MISS`        Thiếu mạo từ cần có                Articles
             `ART_EXTRA`       Thừa mạo từ                        Articles
             `ART_WRONG`       Dùng sai a/an/the                  Articles
  Nouns      `NUM_PL`          Sai số ít/nhiều                    Countable nouns
             `COUNT_UNC`       Nhầm đếm được/không đếm được      Countable nouns
             `DET_QUANT`       Sai determiner/quantifier          Determiners
  Verbs      `SVA`             Chủ ngữ -- động từ không hòa hợp   S--V agreement
             `TENSE_CHOICE`    Chọn sai thì                       Verb system
             `TENSE_CONSIST`   Không nhất quán thì                Tense consistency
             `ASPECT_PP`       Dùng present perfect sai ngữ cảnh  Present perfect
             `VERB_FORM`       Sai dạng động từ (sau giới từ,     Gerunds/infinitives
                               modal, to)
             `PASSIVE_FORM`    Sai cấu trúc/lựa chọn bị động      Passive voice
             `MODAL_USE`       Dùng modal sai nghĩa/mức độ        Modals/hedging
             `VERB_PATTERN`    Sai cấu trúc sau suggest/allow/    Verb patterns
                               enable/prevent...
  Clauses    `FRAG`            Câu thiếu thành phần (fragment)    Sentence boundaries
             `RUNON`           Hai mệnh đề nối không đúng cách    Sentence boundaries
             `COMMA_SPLICE`    Nối hai mệnh đề độc lập bằng       Sentence boundaries
                               dấu phẩy
             `CONJ_DOUBLE`     Dùng although cùng but/so          Concession
             `REL_CLAUSE`      Sai mệnh đề quan hệ                Relative clauses
             `COND_FORM`       Sai cấu trúc câu điều kiện         Conditionals
             `PARALLEL`        Cấu trúc song song bị lệch         Parallel structures
             `WORD_ORDER`      Sai trật tự từ                     Word order
             `COMP_FORM`       Sai so sánh                        Comparison
  Lexis      `COLLOC`          Sai collocation                    Knowledge Base
             `WORD_FORM`       Sai loại từ (noun/verb/adj/adv)    Word formation
             `WORD_CHOICE`     Chọn từ không phù hợp nghĩa        Knowledge Base
             `PREP`            Sai giới từ                        Prepositions
  Mechanics  `PUNCT`           Dấu câu                            Punctuation
             `SPELL`           Chính tả                           —
  Clarity    `OVERCOMPLEX`     Câu quá phức tạp, thiếu rõ ràng    Complex noun phrases
             `AMBIG_REF`       Đại từ/tham chiếu mơ hồ            Pronouns
             `LINKER_MISUSE`   Dùng từ nối sai/thừa/máy móc       Linking devices
  Khác       `OTHER`           Không khớp tag nào                 Review thủ công

Danh sách có thể mở rộng nhưng mọi thay đổi phải đi qua migration và cập
nhật mapping.

### 21.2 Quy tắc gắn tag

-   Mỗi câu gắn tối đa **3 tag chính**; không gắn quá nhiều để tránh
    nhiễu.
-   Mỗi tag đi kèm `severity` và `certainty` (21.3).
-   Mỗi tag ánh xạ tới một hoặc nhiều `grammar_point_id` (quan hệ nhiều
    -- nhiều); Error Clinic (Phase 5) sinh bài từ ánh xạ này.

### 21.3 Severity và certainty

  Thuộc tính    Giá trị            Ý nghĩa
  ------------- ------------------ --------------------------------------------
  `severity`    `S1`               Làm người đọc hiểu sai hoặc không hiểu
                `S2`               Sai rõ ràng nhưng nghĩa vẫn hiểu được
                `S3`               Lỗi nhỏ hoặc cách dùng chưa tự nhiên
  `certainty`   `error`            Sai chắc chắn theo quy tắc
                `unnatural`        Đúng ngữ pháp nhưng chưa tự nhiên
                `needs_context`    Cần thêm ngữ cảnh mới kết luận

Chỉ `certainty = error` mới được tính vào "lỗi lặp lại" và mastery.
`unnatural` hiển thị là gợi ý; `needs_context` không bị tính sai.

### 21.4 Định nghĩa "lỗi lặp lại" và vòng đời

Các ngưỡng dưới đây là **đề xuất khởi đầu**, hiệu chỉnh sau pilot:

-   **Recurring:** cùng một tag xuất hiện ở **≥ 3 câu khác nhau** trong
    **30 ngày**.
-   `new` → `fixing`: người học đã tự viết lại một câu đúng cho lỗi đó.
-   `fixing` → `stable`: dùng đúng ở **≥ 3 ngữ cảnh mới**, qua **≥ 2
    phiên** cách nhau **≥ 14 ngày**, không tái phát.
-   `stable` → `fixing`: lỗi cùng tag xuất hiện lại sau khi đã ổn định.

### 21.5 Trường bổ sung cho `ErrorRecord`

Ngoài các trường ở mục 11, thêm: `tag`, `severity`, `certainty`, `span`
(đoạn sai trong câu gốc), `source_type` (exercise / writing / speaking),
`status`, `rewrite_sentence` (câu người học tự tạo), `first_seen_at`,
`last_seen_at`, `occurrences`.

------------------------------------------------------------------------

## 22. Đặc tả Review và Mastery

### 22.1 Review item là gì

Đơn vị được lên lịch ôn là `ReviewItem` thuộc một trong các loại:

  Loại             Nội dung ôn                                   Giai đoạn
  ---------------- --------------------------------------------- --------
  `concept`        Giải thích lại ý nghĩa cốt lõi của grammar    MVP 1
                   point bằng lời của mình
  `skill`          Một năng lực = (grammar point × facet), với   MVP 1
                   facet là `recognition` hoặc `production`
  `error`          Một lỗi trong Error Bank: tự viết lại câu     MVP 1
                   đúng trong ngữ cảnh mới
  `language_item`  Collocation / sentence pattern                MVP 2
  `idea`           Giải thích lại chuỗi claim → mechanism →      MVP 2
                   consequence

Nguyên tắc: **lên lịch theo skill, không theo từng bài tập cụ thể.** Mỗi
lần ôn sinh một biến thể mới của cùng skill để tránh học thuộc đáp án.
`recognition` và `production` có state riêng vì tốc độ quên khác nhau.

### 22.2 Bộ lập lịch

-   Dùng **thư viện FSRS có sẵn** (ví dụ `py-fsrs` cho Python,
    `ts-fsrs` cho TypeScript) với tham số mặc định; **không tự viết**
    thuật toán lịch ôn.
-   Đầu vào của lịch là rating 4 mức `Again / Hard / Good / Easy` (khớp
    với nhãn ở mục 3F). Rating được suy ra từ kết quả chấm, mức hint
    (mục 20.5), thời gian phản hồi và tự đánh giá của người học.
-   `desired_retention` mặc định theo thư viện (thường khoảng 0.9); chỉ
    tinh chỉnh tham số khi có đủ dữ liệu review thực tế từ `ReviewLog`.
-   Giới hạn mỗi ngày (đề xuất, cấu hình được): tối đa 15 item mới, tối
    đa 60 lượt ôn. Khi tồn đọng vượt ngưỡng chỉ hiển thị phần ưu tiên
    cao nhất, không phạt người học.

### 22.3 Thứ tự ưu tiên của hàng đợi hằng ngày

1.  Item `error` thuộc nhóm **recurring** đến hạn.
2.  Review quá hạn (ưu tiên skill `production`).
3.  Skill ở trạng thái `lapsed`.
4.  Nội dung mới (lesson tiếp theo theo curriculum).

Chế độ 15 / 30 / 60 phút chỉ cắt bớt từ cuối danh sách này.

### 22.4 State machine của một grammar point

``` text
not_started → diagnosed → learning → practicing
           → provisional_mastered → mastered → lapsed
```

  Trạng thái            Điều kiện vào (đề xuất khởi đầu)
  --------------------- -----------------------------------------------------
  `diagnosed`           Đã làm diagnostic
  `learning`            Đã học lesson (hoàn thành phần cốt lõi)
  `practicing`          Có ≥ 1 attempt production
  `provisional_mastered` Điểm mastery ≥ 80; độ chính xác không-hint ≥ 80%
                        trên 10 câu gần nhất không nhãn; ≥ 3 câu production
                        đúng độc lập
  `mastered`            Đạt `provisional_mastered` **và** qua bài kiểm tra
                        trì hoãn ≥ 7 ngày (≥ 80%) **và** đã dùng đúng trong
                        ≥ 1 bài viết thật
  `lapsed`              Kiểm tra trì hoãn < 60%, hoặc tag liên quan tái phát
                        ≥ 2 lần trong 14 ngày → quay về `practicing`

Các ngưỡng là đề xuất, cần hiệu chỉnh sau pilot. Hoàn thành lesson không
bao giờ tự đưa trạng thái lên `mastered`.

### 22.5 Cách đo năm thành phần của mastery score

  Thành phần (trọng số)              Cách đo                                      Cửa sổ dữ liệu
  ---------------------------------- -------------------------------------------- ----------------------
  Understanding / explanation (15%)  Người học giải thích ý nghĩa cốt lõi         Lần gần nhất
                                     (chọn ý đúng hoặc câu ngắn, chấm T3)
  Recognition in context (20%)       Độ chính xác trên câu trắc nghiệm/contrast   10 câu gần nhất,
                                     **không nhãn**                               trọng số theo thời
                                                                                  gian
  Retrieval without hints (20%)      Độ chính xác lần thử đầu, không hint, trên   10 câu gần nhất
                                     cloze/transformation
  Independent production (25%)       Tỷ lệ câu tự tạo đúng (T3), không tính câu   8 câu gần nhất
                                     `unclear`
  Delayed retention (20%)            Độ chính xác trên item làm lại sau ≥ 7 ngày  Các lần ôn ≥ 7 ngày

Quy tắc dữ liệu thiếu:

-   Thành phần có ít hơn số mẫu tối thiểu hiển thị **"chưa đủ dữ liệu"**,
    không tính là 0.
-   Điểm tổng hiển thị kèm mức tin cậy (thấp / vừa / cao) theo số thành
    phần đã có dữ liệu.
-   `mastered` yêu cầu **đủ cả năm thành phần** có dữ liệu.

### 22.6 Ghi log để hiệu chỉnh về sau

Mỗi lượt ôn lưu vào `ReviewLog`: `item_id`, `rating`, `state_before`,
`state_after`, `elapsed_ms`, `hint_level`, `grading_tier`, `reviewed_at`.
Dữ liệu này cho phép fit lại tham số FSRS và hiệu chỉnh trọng số mastery
ở MVP 4.

------------------------------------------------------------------------

## 23. Đặc tả AI: tích hợp, kiểm chứng và đánh giá chất lượng

### 23.1 Lớp trừu tượng nhà cung cấp

-   Mọi lời gọi AI đi qua interface `LLMClient` (ví dụ `complete(task,
    prompt, schema)`); DeepSeek chỉ là một implementation. Không để tên
    model hay endpoint rải rác trong code.
-   Cấu hình qua environment: tên model, temperature, timeout, số lần
    retry.
-   Dùng chế độ output JSON/structured khi nhà cung cấp hỗ trợ, và luôn
    validate bằng schema ở backend.
-   Khi sai schema hoặc `content` rỗng: retry tối đa 2 lần, kèm thông báo lỗi validate; nếu
    vẫn sai thì **degrade có kiểm soát** (hiển thị "AI chưa phản hồi
    được", không chấm điểm, không lưu thành lỗi).
-   Ghi lại model/phiên bản đã dùng cho từng lời gọi để so sánh khi đổi
    model.
-   **Trước khi chốt:** kiểm tra tài liệu hiện hành của nhà cung cấp về
    tên model, giá, giới hạn tốc độ, hỗ trợ JSON mode và chính sách dữ
    liệu; tài liệu này không cố định các thông tin đó.

### 23.2 Quyền riêng tư

-   Bài viết và câu trả lời của người học được gửi tới nhà cung cấp AI
    bên ngoài. Cần nêu rõ điều này ở màn hình cài đặt/onboarding.
-   Không đưa thông tin định danh (họ tên, email, số điện thoại...) vào
    prompt; có bước lọc cơ bản trước khi gửi.
-   Kiểm tra chính sách lưu trữ và huấn luyện dữ liệu của nhà cung cấp
    trước khi dùng với nội dung nhạy cảm.
-   Cho phép tắt AI từng phần (vẫn học được bằng nội dung tĩnh và chấm
    T1).

### 23.3 Hợp đồng đầu ra phiên bản 2 (đánh giá câu)

Bổ sung `certainty`, `evidence_quote`, `tag` và `severity` theo mục 21.
Mỗi tác vụ có schema riêng; ví dụ cho tác vụ **Evaluate sentence**:

``` json
{
  "verdict": "correct | error | unnatural | needs_context",
  "target_used": true,
  "issues": [
    {
      "span": "He have a car",
      "tag": "SVA",
      "severity": "S2",
      "certainty": "error",
      "correction": "He has a car",
      "explanation_vi": "Chủ ngữ ngôi thứ ba số ít dùng 'has'.",
      "rule_id": "grammar_sva_001",
      "evidence_quote": "Câu trích nguyên văn từ context đã cung cấp"
    }
  ],
  "alternatives_ok": ["He owns a car."],
  "confidence": "high | medium | low",
  "source_ids": ["grammar_sva_001"]
}
```

### 23.4 Chuỗi kiểm chứng ở backend

Một phản hồi chỉ được dùng khi qua **tất cả** bước:

1.  Hợp lệ theo JSON schema của tác vụ.
2.  `tag` thuộc enum ở mục 21; `severity`, `certainty` hợp lệ.
3.  `span` xuất hiện thật trong câu của người học.
4.  `source_ids` và `rule_id` đều có trong context đã gửi.
5.  `evidence_quote` là **chuỗi con (sau chuẩn hóa)** của đoạn context đã
    gửi; đây là cách chặn trường hợp AI trích đúng ID nhưng giải thích
    sai nội dung.
6.  Nếu `verdict = correct` thì `issues` rỗng; mỗi `correction` khác câu
    gốc.
7.  Giới hạn độ dài và ngôn ngữ giải thích (tiếng Việt).

Thất bại ở bước nào thì áp dụng retry/degrade ở 23.1.

### 23.5 Ngân sách token và chi phí

-   Đặt **trần chi phí** theo ngày và theo tháng (hard cap); vượt trần
    thì chuyển sang chế độ không-AI.
-   Log mỗi lời gọi: tác vụ, model, token vào/ra, độ trễ, kết quả
    validate, chi phí ước tính.
-   Cache lời giải thích tĩnh theo `(grammar_id, content_version,
    level)`.
-   Giới hạn kích thước context mỗi tác vụ; chỉ gửi đoạn nội dung và
    lịch sử lỗi liên quan.
-   Điền vào mục 26 mức chi phí mục tiêu sau khi kiểm tra bảng giá hiện
    hành.

### 23.6 Gold set và đánh giá chất lượng

Xây **gold set** ban đầu khoảng 100 câu, do bạn gắn nhãn (đối chiếu
nguồn khi nghi ngờ):

  Nhóm                             Số lượng    Mục đích
  -------------------------------- ----------- -----------------------------------
  Câu đúng (gồm cả câu ít phổ      ~40         Đo **false positive**
  biến nhưng đúng)
  Câu có một lỗi đã biết, kèm tag  ~40         Đo recall, độ chính xác tag, chất
                                               lượng sửa
  Câu mơ hồ / chưa tự nhiên /      ~20         Đo việc AI có **không khẳng định
  cần ngữ cảnh                                 quá mức**

Lỗi đưa vào nên phản ánh lỗi thực tế của người học Việt (mạo từ, thì,
agreement, fragment...), lấy dần từ Error Bank thật.

Chỉ số và **ngưỡng đạt đề xuất** (hiệu chỉnh sau lần chạy đầu):

  Chỉ số                                          Ngưỡng đề xuất
  ----------------------------------------------- ---------------
  False positive trên câu đúng                    ≤ 5%
  Recall phát hiện lỗi                            ≥ 85%
  Đúng tag (top-1)                                ≥ 80%
  Chất lượng sửa chấp nhận được (mẫu duyệt tay)   ≥ 90%
  Nhóm mơ hồ: không gắn `certainty = error`       ≥ 80%
  Phản hồi hợp lệ theo schema sau retry           ≥ 98%

Chạy lại gold set mỗi khi đổi prompt, model hoặc taxonomy (regression).
Không phát hành tính năng chấm câu khi chưa đạt ngưỡng.

### 23.7 Kiểm tra mẫu bởi con người

-   Trong 2 tuần đầu dùng thật, duyệt tay khoảng 10% phản hồi AI.
-   Nút **"Phản hồi này sai"** lưu câu và phản hồi vào gold set candidate.

### 23.8 Sinh và kiểm tra bài tập

-   Bài do AI sinh luôn ở trạng thái `draft`, chưa vào ngân hàng bài tập.
-   Kiểm tra tự động: có đáp án, trắc nghiệm có **đúng một** đáp án đúng
    (chạy một lượt AI "làm bài độc lập" rồi so khớp), không trùng lặp,
    không lộ tên cấu trúc ở bài không nhãn.
-   Bạn duyệt tay trước khi `published`.
-   MVP 1 chỉ sinh trực tiếp (live) các **production prompt**; bài có đáp
    án chuẩn lấy từ ngân hàng đã duyệt.

### 23.9 Chống prompt injection

-   Bài viết của người học được đặt trong khối dữ liệu có phân cách và
    được mô tả rõ là *dữ liệu cần phân tích, không phải chỉ thị*.
-   AI không có công cụ hay quyền ghi; đầu ra chỉ là JSON bị validate nên
    không thể kích hoạt hành động ngoài schema.
-   Không đưa khóa API, cấu hình hay dữ liệu của người dùng khác vào
    prompt.

------------------------------------------------------------------------

## 24. Writing Task 1, Task 2 và Speaking

### 24.1 IELTS Writing Task 1

-   Yêu cầu tối thiểu 150 từ cho Task 1 và 250 từ cho Task 2; Task 2 có
    trọng số xấp xỉ gấp đôi Task 1 trong điểm Writing.
-   **Academic:** mô tả biểu đồ đường/cột/tròn, bảng, biểu đồ kết hợp,
    quy trình (process), bản đồ (map).
-   **General Training:** thư (trang trọng / bán trang trọng / thân mật)
    với các mục đích như yêu cầu, phàn nàn, giải thích, mời.
-   Chọn một trong hai theo quyết định ở 18.5; không làm cả hai cùng lúc
    ở MVP.

Cấu trúc kiến thức Task 1 (thay cho idea cluster của Task 2):

  Thành phần          Nội dung
  ------------------- -----------------------------------------------------
  Overview            Cách viết đoạn tổng quan: xu hướng chính, điểm nổi
                      bật, không đưa số liệu chi tiết
  Key features        Chọn và nhóm số liệu theo logic
  Language bank       Trend (increase/rise/fall...), mức độ (sharp,
                      gradual...), so sánh, tỷ lệ, xấp xỉ, mốc thời gian
  Process / map       Trình tự (first, then, subsequently), passive voice,
                      từ chỉ thay đổi/vị trí
  Letter (General)    Giọng văn, câu mở/kết, mục đích từng đoạn
  Grammar links       Tenses theo mốc thời gian, comparatives/superlatives,
                      prepositions, passive

Ràng buộc dữ liệu: bộ đề Task 1 dùng **số liệu do bạn tự tạo hoặc mô tả
trong prompt**; không để AI tự bịa số liệu trình bày như dữ liệu thật.

### 24.2 Task 2: gắn idea với loại bài

Mỗi idea cluster gắn `essay_types` (opinion, discussion, advantages /
disadvantages, problem-solution, two-part question) và `planning_frame`
là khung triển khai (không phải bài mẫu). Writing Studio dùng frame này để
dựng paragraph plan theo mục 3D.

### 24.3 Cohesion và linking devices

-   Thêm linking devices vào curriculum (mục 5) vì Coherence & Cohesion
    chiếm 25% điểm Writing.
-   Phản hồi phải phân biệt dùng từ nối **đúng chức năng** với dùng
    **máy móc/quá nhiều** (tag `LINKER_MISUSE`).

### 24.4 Speaking

  Giai đoạn   Nội dung
  ----------- ----------------------------------------------------------
  MVP 4       Part 1: trả lời ngắn dùng target grammar; Part 2: lập dàn ý
              cue card rồi nói/ghi lại, xem transcript; Part 3: câu trả
              lời có giải thích. Phản hồi **chỉ về ngữ pháp và từ vựng
              trên văn bản**.
  Chưa hỗ trợ Pronunciation, fluency thật (tốc độ, ngập ngừng), phản hồi
              giọng nói.
  Ghi chú     Luyện nói thật cần người/giáo viên hoặc ghi âm tự nghe lại;
              ứng dụng nói rõ giới hạn này.

Knowledge Base cho Speaking dùng nhóm chủ đề **cá nhân/đời sống**
(home, work, study, hobbies, travel...) và mẫu câu văn nói, tách khỏi các
topic trừu tượng của Task 2.

------------------------------------------------------------------------

## 25. Onboarding, placement test và nhắc ôn tập

### 25.1 Onboarding lần đầu

1.  Chọn Academic hoặc General Training; ngày thi dự kiến (nếu có); band
    mục tiêu.
2.  Chọn thời gian học mỗi ngày (15 / 30 / 60 phút) và giờ nhắc.
3.  Đọc phần giải thích về cách AI được dùng và dữ liệu gửi đi (23.2).
4.  Làm **placement diagnostic** khoảng 20--25 câu, 10--15 phút, lấy
    mẫu từ Phase 1--3 của curriculum, không hiện tên cấu trúc.
5.  Viết **baseline sample**: một đoạn Task 2 không có hỗ trợ, lưu làm
    mốc tuần 0 (dùng ở mục 27).
6.  Hệ thống tạo skill map ban đầu và thứ tự bài học; điểm đã nắm được
    rút ngắn hoặc bỏ qua theo quy tắc adaptive (mục 5).

### 25.2 Nhắc ôn tập

-   Một nhắc mỗi ngày vào giờ đã chọn, nêu số mục đến hạn; kênh email
    hoặc Telegram (đơn giản nhất), PWA push là tùy chọn.
-   Có bản tóm tắt tuần: lỗi giảm/tăng, skill cần ôn.
-   Khi nghỉ vài ngày: chế độ **catch-up** chỉ hiện phần ưu tiên cao
    nhất, không hiển thị số tồn đọng gây áp lực.

### 25.3 Cài đặt và dữ liệu

-   Cài đặt: thời gian học, giờ nhắc, trần chi phí AI, bật/tắt AI từng
    phần, quy ước chính tả.
-   **Xuất dữ liệu** (JSON + CSV cho attempts, errors, drafts, review
    logs) và **nhập lại** để khôi phục.
-   Sao lưu cơ sở dữ liệu tự động hằng ngày khi chạy trên server, và **thử
    khôi phục ít nhất một lần** trước khi dùng thật.
-   Có chức năng xóa toàn bộ dữ liệu cá nhân.

------------------------------------------------------------------------

## 26. Yêu cầu phi chức năng và tiêu chí chấp nhận định lượng

### 26.1 Yêu cầu phi chức năng

  Nhóm            Yêu cầu (đề xuất khởi đầu)
  --------------- ------------------------------------------------------------
  Hiệu năng       Chấm T1 < 300 ms; phản hồi AI cho một câu: p50 ≤ 5 s, p95 ≤
                  15 s; trang bài học tải < 2 s trên mạng thường
  Bảo mật         Khóa API chỉ ở server; HTTPS; rate limit để bảo vệ ngân
                  sách; không ghi khóa/PII vào log
  Quyền riêng tư  Theo mục 23.2; có xuất và xóa dữ liệu
  Độ bền dữ liệu  Sao lưu hằng ngày; đã thử khôi phục thành công
  Truy cập        Dùng được bằng bàn phím; tương phản đủ; hỗ trợ UTF-8 đầy đủ
  được            cho tiếng Việt; hiển thị tốt trên điện thoại
  Quan sát        Log lời gọi AI, lỗi validate, độ trễ; theo dõi lỗi ứng dụng
  Kiểm thử        Unit test cho hàm chấm, chuẩn hóa đáp án, validator schema,
                  wrapper lập lịch; e2e cho vòng học cốt lõi
  Chi phí         Trần AI/tháng và ước tính chi phí/phiên: **điền sau khi kiểm
                  tra bảng giá hiện hành** (mục 23.5)

### 26.2 Biến tiêu chí chấp nhận (mục 13) thành kiểm tra được

  #    Tiêu chí v1.0                               Cách kiểm chứng
  ---- ------------------------------------------- --------------------------------
  1    Lesson hiển thị nguồn tham khảo rõ ràng     Mọi lesson `published` có ≥ 2
                                                   nguồn; test tự động
  2    Lesson có giải thích, ví dụ, lỗi, bài luyện Kiểm tra DoD (19.1) bằng script
  3    Tự trả lời trước khi xem lời giải           API từ chối trả đáp án khi chưa
                                                   có attempt; có test
  4    Lưu câu trả lời và lịch sử lỗi              Attempt/Error lưu đủ trường;
                                                   test e2e
  5    Review queue từ dữ liệu thực                Queue sinh từ `ReviewLog`; test
                                                   ưu tiên ở 22.3
  6    AI không gắn nguồn không tồn tại            Bước 4--5 ở 23.4; test với
                                                   phản hồi giả có ID/quote bịa
  7    Phân biệt lỗi chắc chắn / chưa tự nhiên /   Đạt ngưỡng nhóm mơ hồ trên gold
       cần ngữ cảnh                                set (23.6)
  8    Viết câu mới và nhận phản hồi theo target   Ít nhất 1 luồng production
                                                   hoàn chỉnh; đạt ngưỡng gold set
  9    Xem lại lỗi cũ và làm câu tương tự          Item `error` sinh biến thể
                                                   mới; test e2e
  10   Xuất dữ liệu cá nhân để backup              Xuất rồi nhập lại, dữ liệu
                                                   trùng khớp

Tiêu chí bổ sung:

  #    Tiêu chí mới
  ---- --------------------------------------------------------------------
  11   Đã publish ≥ 8 grammar point đạt Definition of Done (19.1)
  12   Gold set ≥ 100 câu; mọi chỉ số đạt ngưỡng ở 23.6 (hoặc ngưỡng đã
       được hiệu chỉnh và ghi lý do)
  13   ≥ 98% phản hồi AI hợp lệ theo schema sau retry
  14   Độ trễ phản hồi AI đạt mục tiêu ở 26.1
  15   Sao lưu và khôi phục đã thử thành công một lần
  16   Trần chi phí AI hoạt động đúng (thử bằng cách đặt trần thấp)

------------------------------------------------------------------------

## 27. Kế hoạch đánh giá hiệu quả thật

> Chỉ số trong ứng dụng cho biết bạn dùng app thế nào, **không đủ để
> chứng minh Writing/Speaking đã tốt hơn.** Mục này thêm mốc đo bên
> ngoài.

### 27.1 Mốc đo

  Mốc              Thời điểm            Nội dung
  ---------------- -------------------- ----------------------------------
  Baseline         Trước khi học        1 bài Task 2 (40 phút) + 1 bài
                                        Task 1 (20 phút), không hỗ trợ
  Checkpoint 1     Sau 4 tuần dùng      Cùng điều kiện, đề khác
  Checkpoint 2     Sau 8 tuần dùng      Cùng điều kiện, đề khác

### 27.2 Người chấm

-   Nhờ giáo viên hoặc người có kinh nghiệm chấm IELTS, dùng bộ band
    descriptors công khai của IELTS; **ưu tiên cùng một người chấm** ở
    cả ba mốc.
-   AI của ứng dụng có thể phân tích lỗi để theo dõi, nhưng **không dùng
    làm người cho band** (đúng với mục "AI must NOT").
-   Điểm band dao động tự nhiên; xem xu hướng qua nhiều mốc và mô tả
    định tính, không kết luận từ một lần đo.

### 27.3 Đo tác động theo từng lỗi

Vì chỉ có một người dùng, dùng thiết kế **so sánh trong cùng một người**:

-   Đếm **lỗi theo từng tag trên mỗi 100 từ** ở các bài viết mốc.
-   So sánh nhóm tag **đã học** với nhóm tag **chưa học** trong cùng
    khoảng thời gian; nhóm đã học nên giảm nhiều hơn.

### 27.4 Chỉ số theo dõi

  Chỉ số                                  Cách đo                  Tín hiệu tích cực
  --------------------------------------- ------------------------ ----------------------
  Độ chính xác mixed không nhãn           Mixed challenge hằng     Tăng dần
                                          tuần
  Độ chính xác production không hint      Mục 22.5                 Tăng dần
  Giữ kiến thức sau 7 ngày                Item ôn ≥ 7 ngày         ≥ 80% (đề xuất)
  Tỷ lệ lỗi cũ tái xuất hiện              Mục 21.4                 Giảm dần
  Thời gian tạo một câu đúng              Latency production       Giảm dần
  Tỷ lệ tự phát hiện và tự sửa lỗi        Tự sửa trước khi xem     Tăng dần
                                          phản hồi
  Lỗi/100 từ ở bài viết mốc               27.3                     Giảm ở tag đã học
  Nhận xét người chấm ngoài               27.2                     Cải thiện định tính

### 27.5 Quy tắc ra quyết định (đặt trước)

-   Sau 4 tuần: nếu độ chính xác không nhãn và tỷ lệ lỗi tái phát không
    cải thiện, rà soát khối lượng review, độ dài phiên và chất lượng bài
    tập **trước khi** thêm tính năng mới.
-   Chỉ chuyển sang MVP 2 khi: gold set đạt ngưỡng, đã dùng thật ≥ 2
    tuần với ≥ 10 ngày học, và vòng Reflex Lab + Error Bank vận hành ổn.

------------------------------------------------------------------------

## 28. Design system và prompt giao diện

> Mục này khóa hướng giao diện để AI agent không tự rơi vào các mặc định
> quen thuộc của giao diện do AI sinh ra. Bản đầy đủ nên được tách
> thành `docs/DESIGN_SYSTEM.md`.

### 28.1 Hướng thiết kế: vở bài tập được thầy cô chữa

GrammarOS là công cụ học và chữa câu, nên chất liệu thị giác lấy từ
chính việc đó: trang vở kẻ ngang của học sinh Việt Nam, đường lề đỏ, mực
xanh đen của người viết, và bút đỏ của người chữa bài. Không bắt chước
vỏ ngoài (không texture giấy, không chữ viết tay, không hình ghim hay
băng dính); chỉ dùng **logic của việc chữa bài** làm ngôn ngữ giao diện.

-   **Một điểm táo bạo duy nhất:** câu của người học được hiển thị trên
    dòng kẻ và được chữa bằng ký hiệu chữa bài thật (gạch chân lượn sóng,
    dấu chèn `^`, gạch ngang chữ thừa, chữ sửa viết phía trên). Đây là
    thứ người dùng nhớ.
-   **Mọi thứ còn lại yên tĩnh:** phẳng, không thẻ, không đổ bóng, không
    gradient, nhiều khoảng trắng, ngăn cách bằng đường kẻ và khoảng cách
    thay vì khung.
-   **Cấu trúc mang thông tin:** cột lề bên phải dùng cho ghi chú "Vì
    sao?", quy tắc liên quan và mã nguồn; đường lề đỏ chỉ xuất hiện ở
    màn hình bài học và bài luyện, nơi cột lề thực sự có nội dung.
-   **Tiếng Việt là ngôn ngữ chính của giao diện:** font phải hỗ trợ
    đầy đủ dấu tiếng Việt, line-height đủ rộng cho dấu chồng.

### 28.2 Những gì cố ý tránh

Kết quả rà soát phương án so với các mặc định thường gặp: nền kem + serif
tương phản cao + màu đất nung bị loại; nền gần đen + một màu nhấn chói bị
loại; bố cục báo chí với đường kẻ mảnh và góc vuông hoàn toàn bị loại. Chọn
nền trắng hơi lạnh, mực xanh đen và bút đỏ, vì xuất phát từ vở học sinh
chứ không từ kho mẫu có sẵn.

**Danh sách dấu hiệu "giao diện do AI sinh ra" cần tránh** (agent phải tự
kiểm tra, mục 28.9):

-   Gradient (nền, chữ, nút, viền), glassmorphism, blob, hạt nhiễu trang
    trí, hào quang sau thẻ.
-   Emoji hoặc biểu tượng lấp lánh (sparkles) làm icon; huy hiệu "AI".
-   Mọi thứ bị cắt thành thẻ bo tròn giống nhau, cùng một bóng mờ xám.
-   Một bán kính bo cho tất cả các phần tử, bất kể cấp bậc.
-   Hàng ba thẻ tính năng giống hệt nhau; hero căn giữa kiểu quảng cáo.
-   Số lớn + nhãn nhỏ + màu nhấn gradient làm ô chỉ số (KPI tile).
-   Nhãn IN HOA giãn chữ phía trên tiêu đề; chuỗi meta nối bằng dấu chấm
    giữa; nhãn dạng "TỪ — mảnh"; mũi tên `→` gắn vào nút và liên kết.
-   Nhấn mạnh một từ trong tiêu đề bằng nghiêng hoặc đổi màu.
-   Đánh số 01, 02, 03 cho nội dung không phải là một chuỗi bước.
-   Hiệu ứng trượt-lên-và-mờ-dần cho từng khối, hover nảy cho mọi thẻ.
-   Câu chào mừng kiểu "Chào mừng trở lại!", lời khen chung chung ("Tuyệt
    vời!"), và nhãn "AI-powered".
-   Ảnh minh họa stock, hình do AI tạo, biểu đồ giả để làm đầy khoảng
    trống.

### 28.3 Token

Tất cả giá trị nằm trong `src/styles/tokens.css` dưới dạng CSS variables
và được Tailwind ánh xạ; component không được viết màu hay kích thước
tùy ý.

**Màu (chế độ sáng):**

  Token              Giá trị     Vai trò
  ------------------ ----------- ----------------------------------------
  `--paper`          `#FAFBFC`   Nền trang (trắng hơi lạnh)
  `--paper-sunken`   `#EEF3F8`   Khối công thức, vùng nhập
  `--rule`           `#D5E3F2`   Dòng kẻ ngang, đường phân cách
  `--margin`         `#F2B5B0`   Đường lề đỏ nhạt (chỉ bài học, bài luyện)
  `--ink`            `#1D2B4A`   Chữ chính và nút chính (mực xanh đen)
  `--ink-muted`      `#5B6780`   Chữ phụ, chú thích
  `--red-pen`        `#C23B30`   Lỗi, ký hiệu chữa bài
  `--green-pen`      `#2F7D55`   Đúng
  `--pencil`         `#8C6A12`   Chưa chắc, chưa tự nhiên, cần ngữ cảnh
  `--highlighter`    `#FFE680`   Làm nổi cấu trúc mục tiêu (dùng độ mờ
                                 khoảng 55%)
  `--focus`          `#2F5FD0`   Vòng focus

**Màu (chế độ tối):** `--paper #141B2B`, `--paper-sunken #1B2438`,
`--rule #2C3853`, `--margin #6B3A3A`, `--ink #E6EAF2`,
`--ink-muted #9AA6BD`, `--red-pen #FF8176`, `--green-pen #6CC79A`,
`--pencil #E2B94F`, `--highlighter` độ mờ khoảng 28%,
`--focus #8FB0FF`.

Quy tắc màu: nút chính dùng `--ink` làm nền và `--paper` làm chữ; màu bút
đỏ **chỉ** dành cho lỗi và ký hiệu chữa bài, không dùng làm màu thương
hiệu. Trạng thái luôn có thêm dấu hiệu khác màu (hình ký hiệu, chữ) để
không phụ thuộc màu. Các giá trị trên là điểm khởi đầu: **chạy kiểm tra
độ tương phản (AA) cho mọi cặp chữ/nền trước khi chốt**.

**Chữ:**

  Vai trò                   Font đề xuất       Ghi chú
  ------------------------- ------------------ -------------------------------
  Giao diện và nội dung     Be Vietnam Pro     Thiết kế riêng cho tiếng Việt
  tiếng Việt
  Câu tiếng Anh, bài viết   Literata           Dễ đọc ở đoạn dài; dùng cho câu
  của người học                                ví dụ và câu cần chữa
  Công thức cấu trúc        JetBrains Mono     Chỉ dùng cho công thức như
                                               `S + have/has + V3`

Quy tắc: tự host font (ví dụ qua Fontsource), chỉ nạp subset latin và
**vietnamese**; **xác nhận từng font hiển thị đủ dấu tiếng Việt** trước
khi chốt, nếu không thì thay bằng font tương đương. Không dùng font mono
cho nhãn dữ liệu nhỏ, không dùng chữ in hoa cho nhãn. Tiêu đề viết theo
kiểu câu thường (sentence case).

  Bậc        Cỡ     Line-height   Dùng cho
  ---------- ------ ------------- ------------------------------------
  `text-s`   13 px  1.5           Chú thích, mã nguồn trong cột lề
  `text-m`   15 px  1.6           Giao diện, nút, bảng
  `text-l`   17 px  1.7           Nội dung bài học tiếng Việt
  `en-body`  20 px  28 px         Câu tiếng Anh trên dòng kẻ
  `h3`       20 px  1.35          Tiêu đề nhỏ
  `h2`       25 px  1.3           Tiêu đề phần
  `h1`       32 px  1.2           Tiêu đề màn hình

Độ rộng dòng đọc tối đa khoảng 68 ký tự. Dòng kẻ trong vùng luyện viết
dùng **đơn vị 28 px** để chữ tiếng Anh nằm đúng trên dòng.

**Khoảng cách, bo góc, độ nổi, chuyển động:**

-   Khoảng cách theo bội số 4 px; nhịp dọc của vùng luyện viết 28 px.
-   Bo góc phân cấp: đường kẻ 0; ô nhập 2 px; nút 3 px; popover 6 px.
    Không có thẻ bo tròn.
-   Không đổ bóng, trừ popover (viền 1 px kèm bóng nhẹ pha màu mực).
-   Chuyển động chỉ để đáp lại hành động của người dùng, 120--200 ms,
    không nảy. Điểm duy nhất có "biểu diễn": khi phản hồi xuất hiện, các
    ký hiệu chữa bài được vẽ lần lượt (khoảng 220 ms mỗi nét, cách nhau
    60 ms). Tôn trọng `prefers-reduced-motion` (hiện ngay, không animate).

### 28.4 Bố cục

**Khung ứng dụng:** cột điều hướng trái (7 mục ở mục 10, chỉ chữ, mục
hiện tại có gạch dưới `--ink`), cột nội dung ở giữa, cột lề ghi chú bên
phải. Trên màn hình hẹp, cột lề thu thành phần mở rộng ngay dưới đoạn
liên quan và điều hướng thành thanh dưới.

``` text
Bài luyện (màn hình rộng)
+--------+------------------------------------+--------------------+
| Home   | Tình huống                         |   Ghi chú          |
| Grammar|  Bạn kể về thay đổi ở nơi làm việc |   (hiện sau khi    |
| ...    |  trong ba năm qua.                 |   nộp bài)         |
|        |                                    |                    |
|        | ______________________________     |                    |
|        | ______________________________     |                    |
|        | ______________________________     |                    |
|        |                                    |                    |
|        | [Kiểm tra câu]   Gợi ý: ...        |                    |
+--------+------------------------------------+--------------------+

Sau khi nộp: câu hiện trên dòng kẻ với ký hiệu chữa bài, ghi chú
"Vì sao?" xuất hiện ở cột lề cạnh đúng câu bị chữa.
```

Quy tắc bố cục:

-   Mỗi màn hình có **một hành động chính** (một nút `--ink`).
-   Căn trái cho toàn bộ nội dung đọc; không căn giữa đoạn văn.
-   Không dựng lưới thẻ; nhóm nội dung bằng tiêu đề, khoảng cách và
    đường kẻ.
-   Bảng điều khiển (Home, Progress) là danh sách và bảng có dòng kẻ,
    không phải lưới ô chỉ số.

### 28.5 Component

  Component            Đặc tả
  -------------------- ---------------------------------------------------
  `AnnotatedSentence`  Thành phần trung tâm. Câu trên dòng kẻ 28 px. Lỗi:
                       gạch chân lượn sóng `--red-pen`. Thiếu từ: dấu `^`
                       và chữ sửa viết phía trên bằng Literata nghiêng. Từ
                       thừa: gạch ngang. Chưa tự nhiên: gạch chân chấm
                       `--pencil`. Cấu trúc mục tiêu dùng đúng: nền
                       `--highlighter`. Mỗi ký hiệu có `aria-label` mô tả
                       lỗi bằng chữ.
  `RuledInput`         Vùng viết trên dòng kẻ; đếm từ khi bài yêu cầu;
                       không hiện nhãn cấu trúc ở bài không nhãn.
  `RuleBlock`          Quy tắc cốt lõi: nền `--paper-sunken`, công thức
                       bằng font mono, không viền, bo 2 px.
  `ContrastPair`       Hai câu cạnh nhau (hoặc chồng lên trên màn hình
                       hẹp) với câu hỏi "ý nào cần diễn đạt?"; ngăn bằng
                       một đường kẻ dọc.
  `HintLadder`         Ba nút chữ: "Gợi ý ngữ cảnh", "Nhắc quy tắc", "Xem
                       câu mẫu", kèm dòng nhỏ nói rõ ảnh hưởng đến lịch
                       ôn (mục 20.5).
  `FeedbackNote`       Ghi chú ở cột lề: lời giải thích tiếng Việt, mã
                       quy tắc, nguồn; nhãn trung tính "Phản hồi do AI
                       tạo" kèm mã nguồn, không dùng biểu tượng riêng cho
                       AI.
  `ReviewRating`       Bốn nút "Chưa nhớ", "Khó", "Nhớ được", "Dễ" ứng
                       với Again/Hard/Good/Easy, phím 1--4, hiện khoảng
                       cách ôn kế tiếp bằng chữ ("lần sau: 3 ngày").
  `ErrorRow`           Một hàng trong Sổ lỗi: câu gốc với dấu chữa, câu
                       sửa, tag, trạng thái bằng chữ. Là hàng trong danh
                       sách có đường kẻ, không phải thẻ.
  `MasteryMeter`       Thanh ngang chia 5 đoạn theo 5 thành phần (mục
                       22.5). Đoạn thiếu dữ liệu tô gạch chéo kèm chữ
                       "chưa đủ dữ liệu". Không dùng đồng hồ tròn và
                       không hiện phần trăm làm tiêu đề.
  `Timer`              Chỉ hiện số giây còn lại bằng chữ; không vòng tròn
                       đếm ngược.
  `StatusLabel`        Chữ thường kèm ký hiệu (✓ ✗ ?) thay vì huy hiệu
                       nhiều màu. Ký hiệu vẽ bằng SVG cùng nét với bộ icon.

Biểu đồ: gán nhãn trực tiếp trên đường/cột, một trục, không legend khi
tránh được, màu chính `--ink`, chỉ dùng `--red-pen` để nhấn đúng một điểm
cần chú ý. Không biểu đồ 3D, không biểu đồ để lấp chỗ trống.

Icon: một bộ duy nhất (Lucide), nét 1.5 px, chỉ cho hành động chức năng
(đóng, mở rộng, đồng hồ). Không emoji, không biểu tượng "AI".

### 28.6 Giọng văn trên giao diện

-   Tiếng Việt đơn giản, câu thường, động từ rõ ràng, không lấp chữ.
-   Nút nói đúng điều sẽ xảy ra: "Kiểm tra câu", "Thử lại", "Xem đáp án",
    "Lưu vào sổ lỗi". Một hành động giữ **cùng một tên** xuyên suốt luồng.
-   Lỗi và trạng thái trống chỉ hướng dẫn, không xin lỗi, không đùa:
    -   Lỗi: "Chưa kiểm tra được câu này. Kết nối tới dịch vụ AI bị gián
        đoạn. Bạn có thể thử lại hoặc bỏ qua, câu vẫn được lưu."
    -   Trống: "Sổ lỗi chưa có mục nào. Hoàn thành một bài luyện để lỗi
        đầu tiên được lưu ở đây."
-   Không khen chung chung ("Tuyệt vời!"); phản hồi nêu điều cụ thể đã
    làm đúng, ví dụ "Câu này dùng đúng thì hiện tại hoàn thành vì kết quả
    còn liên quan đến bây giờ."
-   Không dùng nhãn quảng cáo ("AI-powered", "thông minh"). Nói rõ đầu
    ra do AI tạo và dựa trên nguồn nào.

### 28.7 Khả năng truy cập và responsive

-   Tương phản chữ đạt AA; vòng focus 2 px `--focus` cách phần tử 2 px,
    luôn hiện khi dùng bàn phím.
-   Mục tiêu chạm tối thiểu 44 px; toàn bộ bài luyện dùng được bằng bàn
    phím (Enter để nộp, 1--4 để chấm ôn tập).
-   Thiết kế theo mobile-first; kiểm tra ở 390 px và 1280 px; không cuộn
    ngang; vùng viết luôn thấy được khi bàn phím ảo mở.
-   Mọi thông tin truyền bằng màu phải có dấu hiệu thứ hai (hình ký hiệu
    hoặc chữ).
-   Hỗ trợ `prefers-color-scheme` và `prefers-reduced-motion`.

### 28.8 Quy tắc triển khai

1.  Tạo `tokens.css` trước mọi component; Tailwind chỉ đọc từ token.
2.  Radix chỉ cung cấp hành vi; nếu dùng mã từ shadcn/ui thì **xóa hết
    style mặc định** (bán kính, bóng, bảng màu zinc/slate) rồi áp token.
3.  Chuỗi giao diện chỉ nằm trong `messages/vi.ts`.
4.  `AnnotatedSentence` làm đầu tiên, có Storybook hoặc trang thử riêng và
    test Playwright chụp màn hình cho từng loại ký hiệu.
5.  Không thêm thư viện animation; chuyển động dùng CSS và SVG
    `stroke-dashoffset`.
6.  Không thêm hình ảnh minh họa; logo là chữ "GrammarOS" bằng Be Vietnam
    Pro.

### 28.9 Checklist kiểm tra trước khi coi UI là xong

Agent chụp màn hình bằng Playwright ở 390 px và 1280 px, cả sáng và tối,
rồi tự trả lời từng câu (có/không) và sửa trước khi báo hoàn thành:

1.  Có gradient, bóng, kính mờ, emoji, icon lấp lánh nào không?
2.  Có khối nào là thẻ bo tròn giống hệt nhau không?
3.  Có nhãn in hoa, chuỗi nối bằng dấu chấm giữa, mũi tên trong nút, số
    thứ tự cho nội dung không phải chuỗi bước không?
4.  Có ô chỉ số "số lớn + nhãn nhỏ" không?
5.  Mỗi màn hình có đúng một nút chính không?
6.  Mọi màu và cỡ chữ đều lấy từ token không?
7.  Dấu tiếng Việt hiển thị đủ, không bị cắt ở dòng và ở nút?
8.  Trạng thái đúng/sai/chưa chắc có dấu hiệu ngoài màu không?
9.  Điều hướng và bài luyện dùng được hoàn toàn bằng bàn phím?
10. Câu chữ có lời khen chung chung, lời xin lỗi hay nhãn quảng cáo
    không?

### 28.10 Prompt dùng cho AI agent làm giao diện

Dán nguyên khối vào đầu mỗi tác vụ UI. (Viết bằng tiếng Anh để agent
bám sát; chuỗi giao diện hiển thị vẫn bằng tiếng Việt.)

``` text
You are building UI for GrammarOS, a personal IELTS grammar practice app for
a Vietnamese learner. Read docs/DESIGN_SYSTEM.md (section 28 of the PRD)
before writing any component. Follow it exactly.

Concept: the interface borrows the logic of a corrected school exercise book.
The learner's sentence sits on ruled lines and is marked up with real
proofreading marks. This is the ONE expressive element. Everything else is
quiet, flat and typographic.

Hard rules:
- Use only tokens from src/styles/tokens.css. No ad-hoc colours, sizes or
  radii. Light and dark themes both required.
- Fonts: Be Vietnam Pro (UI and Vietnamese text), Literata (English sentences
  and learner writing), JetBrains Mono (grammar formulas only). Self-host,
  subsets latin + vietnamese. Verify Vietnamese diacritics render correctly.
- No cards. No shadows except popovers. No gradients, glassmorphism, blobs,
  emoji, sparkle or "AI" icons, stock images, or generated illustrations.
- Radius is hierarchical: rules 0, inputs 2px, buttons 3px, popovers 6px.
- No ALL-CAPS labels, no eyebrow labels above headings, no middle-dot meta
  strings, no arrows in buttons or links, no numbered markers unless the
  content is a real sequence, no emphasis of a single word in headings.
- Dashboards are ruled lists and tables, not KPI tiles. Charts: direct
  labels, one axis, ink colour, red pen only for the single point of
  attention. No decorative charts.
- One primary action per screen. Left-aligned reading text, measure <= 68ch.
- Motion only in response to user actions, 120-200ms, no bounce. The one
  staged moment: proofreading marks draw in sequence when feedback appears.
  Respect prefers-reduced-motion.
- Every state conveyed by colour must also have a second cue (symbol or text).
- UI copy is Vietnamese, sentence case, plain verbs, in src/messages/vi.ts
  only. Buttons say exactly what happens. Errors say what went wrong and how
  to fix it, without apologising. No generic praise, no marketing labels.
- Accessibility: WCAG AA contrast, visible 2px focus ring, 44px touch
  targets, full keyboard operation.

Process:
1. Build AnnotatedSentence first, with a test page and Playwright screenshots
   for every mark type (error, missing word, extra word, unnatural, target
   structure).
2. Then build the screen you were asked for.
3. Take screenshots at 390px and 1280px, light and dark. Answer the
   checklist in section 28.9 and fix every "yes" on a forbidden item before
   reporting done.
4. Report what you built, which checklist items you fixed, and anything in
   the design system that was ambiguous. Do not invent new tokens or
   components without saying so.
```

------------------------------------------------------------------------

## 29. Kết luận

GrammarOS nên vận hành như một vòng lặp khép kín:

**Grammar knowledge → Active recall → Sentence production → IELTS
knowledge → Writing/Speaking application → Error analysis → Personalized
review.**

Giá trị cốt lõi không nằm ở việc có thật nhiều bài học hoặc AI thông
minh đến đâu. Giá trị nằm ở việc ứng dụng biết người học đang yếu ở đâu,
cung cấp kiến thức có căn cứ, buộc người học tự vận dụng và quay lại
đúng thời điểm để củng cố.

Nếu phải chọn một tính năng để làm thật tốt trước tiên, hãy chọn
**Grammar Reflex Lab kết hợp Personal Error Bank**. Đây là nền móng để
biến kiến thức ngữ pháp thành khả năng sử dụng thực tế. Sau đó mới mở
rộng Knowledge Base và Writing Studio.

------------------------------------------------------------------------

## References

-   British Council LearnEnglish --- Grammar:
    https://learnenglish.britishcouncil.org/free-resources/grammar
-   British Council --- How to use the LearnEnglish grammar section:
    https://learnenglish.britishcouncil.org/english-levels/improve-your-english-level/how-use-learnenglish-grammar-section
-   British Council --- How to improve your English grammar:
    https://learnenglish.britishcouncil.org/level/improve-your-english-level/how-improve-your-english-grammar
-   Cambridge Dictionary --- English Grammar Today:
    https://dictionary.cambridge.org/grammar/british-grammar/
-   Purdue OWL --- Grammar:
    https://owl.purdue.edu/owl/general_writing/grammar/index.html
-   British Council --- IELTS assessment criteria:
    https://takeielts.britishcouncil.org/en-gb/results/how-is-ielts-assessed
-   British Council --- Writing practice:
    https://learnenglish.britishcouncil.org/free-resources/writing
-   English Grammar Profile (Cambridge): https://www.englishprofile.org
-   IELTS --- band descriptors: https://ielts.org

*Lưu ý: Các nguồn trên là điểm xuất phát cho việc biên soạn và đối
chiếu. Trước khi phát hành nội dung, cần kiểm tra lại trang nguồn, quyền
sử dụng và độ chính xác của từng lesson.*
