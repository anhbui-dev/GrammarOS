import { describe, expect, it } from "vitest";
import { parseFormula } from "./formula";

describe("parseFormula", () => {
  it("keeps every section of a block with blank lines and headings", () => {
    const out = parseFormula(
      "A    B    C    D\nI    me   my   mine\nyou  you  your  yours\nhe   him  his  his\n\nChủ ngữ giả:\n  It + be + adj   It is easy.",
    );
    expect(out).toHaveLength(2);
    expect(out[0].header).toBe(true);
    expect(out[1]).toEqual({ title: "Chủ ngữ giả", header: false, rows: [["It + be + adj", "It is easy."]] });
  });

  it("aligns a continuation line under the second column", () => {
    const [s] = parseFormula("Cause      Result + because + S + V\n                         Because + S + V, result.");
    expect(s.rows[1]).toEqual(["", "Because + S + V, result."]);
  });
});
