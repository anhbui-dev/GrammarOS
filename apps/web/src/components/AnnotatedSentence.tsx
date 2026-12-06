import { type Mark, segments } from "@/lib/marks";

// One expressive element of the UI (28.1): the learner's sentence on ruled lines, marked like a teacher would.
// Text sits on every other rule (56px) so corrections fit in the line above.

const DRAW_MS = 220;
const GAP_MS = 60;

function Wave({ color, dotted }: { color: string; dotted?: boolean }) {
  return (
    <svg aria-hidden className="pointer-events-none absolute -bottom-1 left-0 h-[6px] w-full overflow-visible"
      viewBox="0 0 100 6" preserveAspectRatio="none">
      {dotted ? (
        <line x1="0" y1="3" x2="100" y2="3" stroke={color} strokeWidth="2" strokeDasharray="2 4"
          vectorEffect="non-scaling-stroke" />
      ) : (
        <path d={wavePath()} fill="none" stroke={color} strokeWidth="1.5" vectorEffect="non-scaling-stroke" />
      )}
    </svg>
  );
}

function wavePath() {
  let d = "M0 3";
  for (let x = 0; x < 100; x += 4) d += ` Q${x + 1} 0 ${x + 2} 3 T${x + 4} 3`;
  return d;
}

const KIND_LABEL: Record<Mark["kind"], string> = {
  replace: "Lỗi, sửa thành",
  insert: "Thiếu từ, thêm",
  delete: "Thừa, bỏ",
  unnatural: "Chưa tự nhiên, gợi ý",
  target: "Cấu trúc mục tiêu dùng đúng",
};

export function AnnotatedSentence({
  text,
  marks = [],
  animate = true,
  className = "",
}: {
  text: string;
  marks?: Mark[];
  animate?: boolean;
  className?: string;
}) {
  const segs = segments(text, marks);
  return (
    <p className={`ruled font-en text-en [--line:28px] leading-[56px] pt-[14px] ${className}`}>
      {segs.map((s, k) => {
        if (!s.mark) return <span key={k}>{s.text}</span>;
        const m = s.mark;
        const delay = { animationDelay: `${(s.index ?? 0) * (DRAW_MS + GAP_MS)}ms` };
        const draw = animate ? "mark-draw" : "";
        const aria = `${KIND_LABEL[m.kind]}${m.above ? ` “${m.above}”` : ""}${m.label ? `. ${m.label}` : ""}`;
        const above = m.above ? (
          <span aria-hidden style={delay}
            className={`${draw} absolute bottom-[30px] left-0 whitespace-nowrap font-en text-l italic leading-none ${
              m.kind === "unnatural" ? "text-pencil" : "text-red-pen"}`}>
            {m.above}
          </span>
        ) : null;

        if (m.kind === "insert") {
          return (
            <span key={k} role="mark" aria-label={aria} className="relative inline-block w-0 leading-[28px]">
              {"​"}
              {above}
              <svg aria-hidden style={delay} className={`${draw} absolute -bottom-2 -left-[5px] h-[10px] w-[10px]`}
                viewBox="0 0 10 10">
                <polyline points="0,10 5,1 10,10" fill="none" stroke="var(--red-pen)" strokeWidth="1.5" />
              </svg>
            </span>
          );
        }
        if (m.kind === "target") {
          return (
            <mark key={k} aria-label={aria} className="bg-highlighter text-ink">
              {s.text}
            </mark>
          );
        }
        return (
          <span key={k} role="mark" aria-label={aria} className="relative inline-block leading-[28px]">
            {above}
            <span className={m.kind === "delete" ? "text-ink-muted" : ""}>{s.text}</span>
            {m.kind === "delete" ? (
              <svg aria-hidden style={delay}
                className={`${draw} pointer-events-none absolute left-0 top-1/2 h-[2px] w-full`}
                viewBox="0 0 100 2" preserveAspectRatio="none">
                <line x1="0" y1="1" x2="100" y2="1" stroke="var(--red-pen)" strokeWidth="1.5"
                  vectorEffect="non-scaling-stroke" />
              </svg>
            ) : (
              <span style={delay} className={`${draw} absolute inset-0`}>
                <Wave color={m.kind === "unnatural" ? "var(--pencil)" : "var(--red-pen)"} dotted={m.kind === "unnatural"} />
              </span>
            )}
          </span>
        );
      })}
    </p>
  );
}
