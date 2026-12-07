// A lesson's formula block is plain text with columns aligned by spaces; turn it into sections of table rows.
export type Section = { title?: string; header: boolean; rows: string[][] };

export function parseFormula(text: string): Section[] {
  const sections: Section[] = [];
  let cur: Section | null = null;
  const open = (title?: string) => {
    cur = { title, header: false, rows: [] };
    sections.push(cur);
    return cur;
  };
  const lines = text.replace(/\r/g, "").split("\n");
  lines.forEach((line, i) => {
    if (!line.trim()) {
      cur = null;
      return;
    }
    const indent = line.length - line.trimStart().length;
    const cells = line.trim().split(/ {2,}/);
    const next = lines[i + 1] ?? "";
    // a heading is an unindented single phrase that introduces indented lines, or ends with ":"
    if (indent === 0 && cells.length === 1 && (/^\s/.test(next) || cells[0].endsWith(":"))) {
      open(cells[0].replace(/:$/, ""));
      return;
    }
    // a deeply indented line continues the column after the label, which stays empty
    (cur ?? open()).rows.push(indent >= 10 ? ["", ...cells] : cells);
  });
  // only a wide grid (the pronoun table) has a header row
  for (const s of sections) s.header = s.rows.length >= 4 && s.rows.every((r) => r.length >= 4);
  return sections.filter((s) => s.title || s.rows.length);
}
