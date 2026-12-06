// Turns grader issues into proofreading marks over a sentence (PRD 28.5).

export type MarkKind = "replace" | "insert" | "delete" | "unnatural" | "target";

export type Mark = {
  start: number; // char offsets in the sentence; insert marks have start === end
  end: number;
  kind: MarkKind;
  above?: string; // correction written above the line
  label: string; // spoken description for screen readers
};

export type IssueLike = { span: string; correction?: string; certainty?: string; explanation?: string };

const MAX_ABOVE = 32;
const words = (s: string) => s.split(/(\s+)/); // keeps separators so offsets stay exact

/** Word-level diff of span -> correction: common prefix/suffix stay plain, the middle is marked. */
export function marksFromIssue(text: string, issue: IssueLike, from = 0): Mark[] {
  const at = text.indexOf(issue.span, from);
  if (at < 0 || !issue.span) return [];
  const label = issue.explanation ?? "";
  const unsure = !!issue.certainty && issue.certainty !== "error";
  const a = words(issue.span);
  const b = words(issue.correction ?? "");
  let p = 0;
  while (p < a.length && p < b.length && a[p] === b[p]) p++;
  let q = 0;
  while (q < a.length - p && q < b.length - p && a[a.length - 1 - q] === b[b.length - 1 - q]) q++;
  const pre = a.slice(0, p).join("").length;
  const midA = a.slice(p, a.length - q).join("");
  const midB = b.slice(p, b.length - q).join("").trim();
  const start = at + pre;
  // a long rewrite does not fit above the line; the corrected sentence is shown in full elsewhere
  const above = midB.length <= MAX_ABOVE ? midB : undefined;
  if (unsure) {
    const lead = midA.length - midA.trimStart().length;
    const s = start + lead;
    return midA.trim() ? [{ start: s, end: s + midA.trim().length, kind: "unnatural", above, label }]
      : [{ start, end: start, kind: "insert", above, label }];
  }
  if (!midA.trim()) {
    return [{ start, end: start, kind: "insert", above, label }];
  }
  // keep the mark off surrounding spaces
  const lead = midA.length - midA.trimStart().length;
  const s = start + lead;
  const e = s + midA.trim().length;
  if (!midB) return [{ start: s, end: e, kind: "delete", label }];
  return [{ start: s, end: e, kind: "replace", above, label }];
}

export function marksFromIssues(text: string, issues: IssueLike[]): Mark[] {
  return issues.flatMap((i) => marksFromIssue(text, i)).sort((x, y) => x.start - y.start);
}

export type Segment = { text: string; mark?: Mark; index?: number };

/** Splits the sentence into plain and marked segments. Overlapping marks: the later one is dropped. */
export function segments(text: string, marks: Mark[]): Segment[] {
  const out: Segment[] = [];
  let pos = 0;
  let i = 0;
  for (const m of marks) {
    if (m.start < pos) continue;
    if (m.start > pos) out.push({ text: text.slice(pos, m.start) });
    out.push({ text: text.slice(m.start, m.end), mark: m, index: i++ });
    pos = m.end;
  }
  if (pos < text.length) out.push({ text: text.slice(pos) });
  return out;
}
