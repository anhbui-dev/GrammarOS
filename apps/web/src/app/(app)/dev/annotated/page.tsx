import { AnnotatedSentence } from "@/components/AnnotatedSentence";
import { H1, H3 } from "@/components/ui";
import { marksFromIssue } from "@/lib/marks";
import { vi } from "@/messages/vi";

// Test page for every proofreading mark (28.8), used by the screenshot check.
const T = "Although it rains, but he have went to the office yesterday.";
const CASES = [
  { name: "Lỗi (gạch lượn sóng)", text: "He have a car.", marks: marksFromIssue("He have a car.", { span: "He have", correction: "He has" }) },
  { name: "Thiếu từ (dấu chèn)", text: "I went to cinema.", marks: marksFromIssue("I went to cinema.", { span: "to cinema", correction: "to the cinema" }) },
  { name: "Thừa từ (gạch ngang)", text: "I am agree with this view.", marks: marksFromIssue("I am agree with this view.", { span: "am agree", correction: "agree" }) },
  { name: "Chưa tự nhiên (gạch chấm)", text: "I very like reading.", marks: marksFromIssue("I very like reading.", { span: "very like", correction: "really like", certainty: "unnatural" }) },
  { name: "Cấu trúc mục tiêu", text: "I have lived here since 2018.", marks: [{ start: 2, end: 12, kind: "target" as const, label: "" }] },
  { name: "Nhiều ký hiệu", text: T, marks: [
    ...marksFromIssue(T, { span: "but he", correction: "he" }),
    ...marksFromIssue(T, { span: "have went", correction: "went" }),
  ] },
];

export default function Dev() {
  return (
    <div className="max-w-3xl">
      <H1>{vi.dev.title}</H1>
      {CASES.map((c) => (
        <section key={c.name} data-testid={c.name}>
          <H3>{c.name}</H3>
          <AnnotatedSentence text={c.text} marks={c.marks} />
        </section>
      ))}
    </div>
  );
}
