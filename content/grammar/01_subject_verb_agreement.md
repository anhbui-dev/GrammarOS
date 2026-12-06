---
id: grammar_sva_001
title: Subject–verb agreement
category: sentence_foundations
cefr_level: B1
order: 1
variety: en-GB
review_status: published
content_version: 1
last_verified_at: 2026-12-06
reviewer_note: "AI duyệt tự động ngày 2026-12-06 theo yêu cầu người học. Purdue OWL xác nhận each/everyone/nobody + động từ số ít, 'there' chia theo danh từ sau, neither…nor chia theo chủ ngữ gần nhất; British Council xác nhận information/equipment/advice là danh từ không đếm được. Quy tắc the number of / a number of và chủ ngữ V-ing chưa có trích dẫn trực tiếp từ hai nguồn này."
error_tags: [SVA, NUM_PL]
quick_rule: "Động từ chia theo chủ ngữ thật: chủ ngữ số ít ngôi thứ ba thì thêm -s/-es (hoặc is/has/was); chủ ngữ số nhiều thì giữ nguyên (are/have/were)."
sources:
  - id: purdue_owl_sva
    publisher: Purdue OWL (Purdue University)
    title: "Making Subjects and Verbs Agree"
    url: https://owl.purdue.edu/owl/general_writing/grammar/subject_verb_agreement.html
    variety: en-US
    retrieved_at: 2026-12-06
  - id: bc_uncount_nouns
    publisher: British Council LearnEnglish
    title: "Uncount nouns"
    url: https://learnenglish.britishcouncil.org/free-resources/grammar/english-grammar-reference/uncount-nouns
    variety: en-GB
    retrieved_at: 2026-12-06
contrast_pair:
  a: "The number of tourists has risen sharply."
  b: "A number of tourists have complained about the prices."
  question: "Câu nào nói về một con số tổng, câu nào nói về nhiều du khách?"
examples:
  - sentence: "Every student has a laptop."
    context: đời sống
    why_it_works: "Every đi với danh từ số ít, nên động từ cũng số ít: has."
  - sentence: "The quality of public services depends on funding."
    context: IELTS
    why_it_works: "Chủ ngữ thật là 'quality' (số ít); 'of public services' chỉ là phần bổ nghĩa nên không quyết định động từ."
  - sentence: "Many young people prefer to live in cities."
    context: IELTS
    why_it_works: "'People' là danh từ số nhiều, nên động từ giữ nguyên: prefer."
  - sentence: "Information about the courses is available online."
    context: công việc
    why_it_works: "'Information' không đếm được, luôn đi với động từ số ít."
  - sentence: "Reading books improves vocabulary."
    context: IELTS
    why_it_works: "Chủ ngữ là một hoạt động (V-ing), được xem là số ít: improves."
  - sentence: "There are several reasons for this trend."
    context: IELTS
    why_it_works: "Sau 'there', động từ chia theo danh từ đứng sau: 'several reasons' số nhiều nên dùng are."
mistakes:
  - incorrect: "He have a car."
    correct: "He has a car."
    explanation: "Ngôi thứ ba số ít dùng has."
    cause: "Tiếng Việt không chia động từ theo chủ ngữ, nên dễ quên đổi have thành has."
  - incorrect: "The number of cars are increasing."
    correct: "The number of cars is increasing."
    explanation: "Chủ ngữ là 'the number' (một con số), số ít."
    cause: "Nhìn thấy 'cars' đứng ngay trước động từ nên chia theo nó."
  - incorrect: "Each of the students have a book."
    correct: "Each of the students has a book."
    explanation: "'Each of + danh từ số nhiều' vẫn là số ít."
    cause: "Bị danh từ số nhiều 'students' ngay trước động từ đánh lừa."
  - incorrect: "Technology make our lives easier."
    correct: "Technology makes our lives easier."
    explanation: "'Technology' ở đây là danh từ không đếm được, động từ số ít."
    cause: "Nghĩ 'công nghệ' là nhiều thứ nên chia số nhiều."
  - incorrect: "There is many problems in big cities."
    correct: "There are many problems in big cities."
    explanation: "Động từ sau 'there' chia theo 'many problems' (số nhiều)."
    cause: "Học thuộc cụm 'there is' như một khối cố định."
exercises:
  - id: d1
    phase: diagnostic
    type: mcq
    prompt: "Online learning ___ students to study at their own pace."
    options: [allow, allows, allowing]
    answer: allows
    explanation: "'Online learning' là chủ ngữ số ít (không đếm được), nên dùng allows."
  - id: d2
    phase: diagnostic
    type: mcq
    prompt: "The number of people living alone ___ risen in recent years."
    options: [have, has]
    answer: has
    explanation: "Chủ ngữ thật là 'the number', số ít."
  - id: d3
    phase: diagnostic
    type: mcq
    prompt: "There ___ a lot of reasons why people move abroad."
    options: [is, are]
    answer: are
    explanation: "Động từ chia theo 'a lot of reasons' (số nhiều)."
  - id: r1
    type: mcq
    prompt: "Air pollution in big cities ___ a serious health problem."
    options: [is, are]
    answer: is
    explanation: "Chủ ngữ thật là 'air pollution', không phải 'cities'."
  - id: r2
    type: mcq
    prompt: "The children in this school ___ uniforms."
    options: [wear, wears]
    answer: wear
    explanation: "'Children' là số nhiều."
  - id: r3
    type: mcq
    prompt: "Each of these policies ___ advantages and disadvantages."
    options: [has, have]
    answer: has
    explanation: "'Each of' + danh từ số nhiều vẫn chia số ít."
  - id: r4
    type: mcq
    prompt: "Doing regular exercise ___ reduce stress."
    options: [help, helps]
    answer: helps
    explanation: "Chủ ngữ V-ing được xem là số ít."
  - id: r5
    type: mcq
    prompt: "The equipment in the laboratories ___ very expensive."
    options: [is, are]
    answer: is
    explanation: "'Equipment' không đếm được."
  - id: r6
    type: mcq
    prompt: "A number of students ___ asked for more online classes."
    options: [has, have]
    answer: have
    explanation: "'A number of' nghĩa là 'nhiều', đi với động từ số nhiều."
  - id: e1
    type: error_correction
    prompt: "Câu sau có một lỗi. Viết lại câu đúng."
    sentence: "My brother work in a bank."
    answer: "My brother works in a bank."
    error_tag: SVA
    explanation: "'My brother' là ngôi thứ ba số ít: works."
  - id: e2
    type: error_correction
    prompt: "Câu sau có một lỗi. Viết lại câu đúng."
    sentence: "The price of houses in big cities are rising quickly."
    answer: "The price of houses in big cities is rising quickly."
    error_tag: SVA
    explanation: "Chủ ngữ thật là 'the price'."
  - id: e3
    type: error_correction
    prompt: "Câu sau có một lỗi. Viết lại câu đúng."
    sentence: "Everyone want to have a good job."
    answer: "Everyone wants to have a good job."
    error_tag: SVA
    explanation: "'Everyone' chia như số ít."
  - id: e4
    type: error_correction
    prompt: "Câu sau có một lỗi. Viết lại câu đúng."
    sentence: "There is many advantages to living in the countryside."
    answer: "There are many advantages to living in the countryside."
    error_tag: SVA
    explanation: "Động từ chia theo 'many advantages'."
  - id: e5
    type: error_correction
    prompt: "Câu sau có một lỗi. Viết lại câu đúng."
    sentence: "This information are very useful."
    answer: "This information is very useful."
    error_tag: SVA
    explanation: "'Information' không đếm được, dùng is."
  - id: e6
    type: error_correction
    prompt: "Câu sau có một lỗi. Viết lại câu đúng."
    sentence: "She don't like crowded places."
    answer: "She doesn't like crowded places."
    error_tag: SVA
    explanation: "Ngôi thứ ba số ít dùng doesn't."
  - id: g1
    type: gap_fill
    prompt: "Learning a foreign language ___ a lot of time. (take)"
    answer: takes
    error_tag: SVA
    explanation: "Chủ ngữ V-ing, số ít."
  - id: g2
    type: gap_fill
    prompt: "Most of my friends ___ in Hanoi. (live)"
    answer: live
    error_tag: SVA
    explanation: "'Most of my friends' là số nhiều."
  - id: g3
    type: gap_fill
    prompt: "Neither the teacher nor the students ___ happy with the new timetable. (be, hiện tại)"
    answer: are
    error_tag: SVA
    explanation: "Với neither ... nor, động từ chia theo danh từ gần nhất: 'the students'."
  - id: t1
    type: transformation
    prompt: "Viết lại câu, đổi chủ ngữ thành 'My sister'."
    sentence: "My parents work in a hospital."
    answer: "My sister works in a hospital."
    required_pattern: "\\bworks\\b"
    error_tag: SVA
    explanation: "Chủ ngữ mới số ít nên động từ đổi thành works."
  - id: p1
    type: production
    prompt: "Mô tả thói quen hằng ngày của một người bạn thân trong một câu."
    model_answer: "My best friend goes to the gym every morning before work."
    hints: ["Người bạn là một người: chủ ngữ số ít.", null, null]
  - id: p2
    type: production
    prompt: "Nêu một vấn đề ở thành phố bạn sống, bắt đầu câu bằng 'The number of'."
    model_answer: "The number of cars in Hanoi is increasing every year."
  - id: p3
    type: production
    prompt: "Viết một câu về lợi ích của việc đọc sách, dùng một hoạt động (V-ing) làm chủ ngữ."
    model_answer: "Reading books helps children develop their imagination."
  - id: p4
    type: production
    prompt: "IELTS Task 2: nêu một tác hại của việc dùng mạng xã hội quá nhiều trong một câu."
    model_answer: "Spending too much time on social media makes it harder for teenagers to concentrate."
  - id: c1
    type: concept
    prompt: "Giải thích bằng lời của bạn: vì sao viết 'The number of students is increasing' mà không viết 'are'?"
    model_answer: "Chủ ngữ thật là 'the number' (một con số, số ít); 'of students' chỉ bổ nghĩa nên không quyết định động từ."
---
## core_meaning
Trong câu tiếng Anh, động từ phải khớp với chủ ngữ về số: chủ ngữ số ít thì động từ số ít, chủ ngữ số nhiều thì động từ số nhiều. Ở thì hiện tại đơn, khác biệt này hiện rõ nhất ở ngôi thứ ba số ít (he, she, it, một danh từ số ít): động từ thêm -s hoặc -es.

Tiếng Việt không đổi hình thức động từ theo chủ ngữ, vì vậy người Việt thường viết đúng ý nhưng quên -s. Việc quan trọng nhất là tìm đúng **chủ ngữ thật** trước khi chia động từ.

## form
```
Chủ ngữ số ít (ngôi 3)  + V-s/es     The city grows.
Chủ ngữ số nhiều        + V          Cities grow.
be:   is / was (số ít)      are / were (số nhiều)
have: has (số ít)           have (số nhiều)
do:   does (số ít)          do (số nhiều)
```

## when_to_use
- Mọi câu có động từ ở thì hiện tại, và với **be** ở quá khứ (was/were).
- Tìm chủ ngữ thật: bỏ qua cụm bổ nghĩa như *of + danh từ*, *in + nơi chốn*. *The quality of the roads* **is** poor.
- *Each, every, everyone, nobody* đi với động từ số ít.
- Danh từ không đếm được (*information, equipment, advice*) đi với động từ số ít.
- Chủ ngữ là V-ing (*Reading books*) đi với động từ số ít.
- *The number of* + danh từ số nhiều: số ít. *A number of* + danh từ số nhiều: số nhiều.
- Sau *there*, động từ chia theo danh từ đứng sau: *there is a reason*, *there are two reasons*.

## when_not_to_use
- Sau động từ khuyết thiếu (*can, should, will, must*) động từ luôn ở dạng nguyên mẫu: *She can speak* (không phải *can speaks*).
- Sau *do/does/did* trong câu hỏi và phủ định, động từ chính ở dạng nguyên mẫu: *Does he work?* (không phải *Does he works?*).
- Ở thì quá khứ đơn, động từ thường không đổi theo chủ ngữ (*he worked, they worked*); chỉ **be** đổi (*was/were*).

## contrast
*The number of* và *a number of* nhìn giống nhau nhưng nghĩa khác: *the number of tourists* là **một con số** (số ít), còn *a number of tourists* nghĩa là **nhiều du khách** (số nhiều). Hãy hỏi: mình đang nói về con số, hay về những người/vật?
