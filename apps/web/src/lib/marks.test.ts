import { describe, expect, it } from "vitest";
import { marksFromIssue, segments } from "./marks";

const T = "He have a car and I am agree with it.";

describe("marksFromIssue", () => {
  it("replace marks only the changed word", () => {
    const [m] = marksFromIssue(T, { span: "He have", correction: "He has" });
    expect(T.slice(m.start, m.end)).toBe("have");
    expect(m).toMatchObject({ kind: "replace", above: "has" });
  });
  it("extra word becomes a delete mark", () => {
    const [m] = marksFromIssue(T, { span: "am agree", correction: "agree" });
    expect(T.slice(m.start, m.end)).toBe("am");
    expect(m.kind).toBe("delete");
  });
  it("missing word becomes a caret insert", () => {
    const t = "I went to cinema.";
    const [m] = marksFromIssue(t, { span: "to cinema", correction: "to the cinema" });
    expect(m.kind).toBe("insert");
    expect(m.above).toBe("the");
    expect(m.start).toBe(m.end);
    expect(t.slice(m.start)).toBe("cinema.");
  });
  it("non-error certainty is a pencil suggestion", () => {
    const [m] = marksFromIssue(T, { span: "a car", correction: "one car", certainty: "unnatural" });
    expect(m.kind).toBe("unnatural");
  });
  it("a whole-sentence suggestion marks only the changed words, never a long line above", () => {
    const t = "I have seen quite a lot changes in my life, and as i grow older i work more.";
    const [m] = marksFromIssue(t, { span: t, correction: t.replace("a lot changes", "a lot of changes"), certainty: "unnatural" });
    expect(m.kind).toBe("insert");
    expect(m.above).toBe("of");
    const [n] = marksFromIssue(t, { span: t, correction: "Many things in my life have changed, and I now work much harder.", certainty: "unnatural" });
    expect(n.above).toBeUndefined();
  });
  it("span not in sentence yields nothing", () => {
    expect(marksFromIssue(T, { span: "She have", correction: "She has" })).toEqual([]);
  });
});

describe("segments", () => {
  it("rebuilds the full sentence", () => {
    const marks = [
      ...marksFromIssue(T, { span: "He have", correction: "He has" }),
      ...marksFromIssue(T, { span: "am agree", correction: "agree" }),
    ];
    const segs = segments(T, marks);
    expect(segs.map((s) => s.text).join("")).toBe(T);
    expect(segs.filter((s) => s.mark).map((s) => s.index)).toEqual([0, 1]);
  });
});
