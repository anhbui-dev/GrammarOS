"use client";

import { useEffect, useState } from "react";
import { vi } from "@/messages/vi";

// Small building blocks of the design system (PRD 28.5). Flat, typographic, no cards.

type BtnProps = React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "text" | "quiet" };

export function Button({ variant = "quiet", className = "", ...p }: BtnProps) {
  const base = "min-h-11 rounded-btn text-m transition-colors duration-150 disabled:opacity-50 disabled:cursor-not-allowed";
  const styles = {
    primary: "px-4 bg-ink text-paper font-semibold hover:bg-ink/90",
    quiet: "px-4 border border-rule text-ink hover:border-ink-muted",
    text: "text-left text-ink underline decoration-rule underline-offset-4 hover:decoration-ink",
  }[variant];
  return <button type="button" className={`${base} ${styles} ${className}`} {...p} />;
}

export function H1({ children }: { children: React.ReactNode }) {
  return <h1 className="text-h1 font-semibold mb-6">{children}</h1>;
}
export function H2({ children, id }: { children: React.ReactNode; id?: string }) {
  return <h2 id={id} className="text-h2 font-semibold mt-10 mb-3">{children}</h2>;
}
export function H3({ children }: { children: React.ReactNode }) {
  return <h3 className="text-h3 font-semibold mt-6 mb-2">{children}</h3>;
}
export function Muted({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <p className={`text-ink-muted ${className}`}>{children}</p>;
}

export function Prose({ text }: { text: string }) {
  // Minimal markdown: paragraphs, "- " bullets, *em*, **strong**, ```code``` blocks as RuleBlock.
  const blocks = text.split(/\n{2,}/);
  return (
    <div className="max-w-[68ch] text-l space-y-3">
      {blocks.map((b, i) => {
        if (b.startsWith("```")) return <RuleBlock key={i} text={b.replace(/^```\w*\n?|```$/g, "")} />;
        // a lead-in line followed by "- " bullets is common: lead-in paragraph, then the list
        const lines = b.split("\n");
        const first = lines.findIndex((l) => l.startsWith("- "));
        if (first >= 0 && lines.slice(first).every((l) => l.startsWith("- "))) {
          return (
            <div key={i}>
              {first > 0 && <p>{inline(lines.slice(0, first).join(" "))}</p>}
              <ul className="list-disc pl-6 space-y-1">
                {lines.slice(first).map((l, j) => <li key={j}>{inline(l.slice(2))}</li>)}
              </ul>
            </div>
          );
        }
        return <p key={i}>{inline(b)}</p>;
      })}
    </div>
  );
}

function inline(s: string): React.ReactNode[] {
  return s.split(/(\*\*[^*]+\*\*|\*[^*]+\*)/g).map((part, i) =>
    part.startsWith("**") ? <strong key={i} className="font-semibold">{part.slice(2, -2)}</strong>
      : part.startsWith("*") ? <em key={i} className="font-en not-italic">{part.slice(1, -1)}</em>
      : part,
  );
}

export function RuleBlock({ text }: { text: string }) {
  return (
    <pre className="bg-paper-sunken rounded-input px-4 py-3 font-mono text-s leading-relaxed overflow-x-auto whitespace-pre">
      {text.trim()}
    </pre>
  );
}

export function ContrastPair({ a, b, question }: { a: string; b: string; question?: string }) {
  return (
    <div className="max-w-[68ch]">
      <div className="grid sm:grid-cols-2 border-y border-rule">
        <p className="font-en text-en py-4 sm:pr-6">{a}</p>
        <p className="font-en text-en py-4 sm:pl-6 border-t sm:border-t-0 sm:border-l border-rule">{b}</p>
      </div>
      {question && <p className="mt-2 text-ink-muted">{question}</p>}
    </div>
  );
}

const ICONS = {
  ok: <polyline points="3,9 7,13 15,4" />,
  bad: <><line x1="4" y1="4" x2="14" y2="14" /><line x1="14" y1="4" x2="4" y2="14" /></>,
  unsure: <><path d="M6 6.5a3 3 0 1 1 4 2.8c-.7.3-1 .8-1 1.5v.7" /><circle cx="9" cy="14.5" r=".6" /></>,
};

export function StatusLabel({ kind, children }: { kind: "ok" | "bad" | "unsure"; children: React.ReactNode }) {
  const color = { ok: "text-green-pen", bad: "text-red-pen", unsure: "text-pencil" }[kind];
  return (
    <span className={`inline-flex items-center gap-2 font-semibold ${color}`} role="status">
      <svg aria-hidden width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" strokeWidth="1.5"
        strokeLinecap="round" strokeLinejoin="round">
        {ICONS[kind]}
      </svg>
      {children}
    </span>
  );
}

export function Timer({ seconds, onEnd }: { seconds: number; onEnd: () => void }) {
  const [left, setLeft] = useState(seconds);
  useEffect(() => {
    if (left <= 0) {
      onEnd();
      return;
    }
    const t = setTimeout(() => setLeft((l) => l - 1), 1000);
    return () => clearTimeout(t);
  }, [left, onEnd]);
  return <span className="text-ink-muted" aria-live="off">{left > 0 ? vi.ex.timer(left) : vi.ex.timeUp}</span>;
}

const WEIGHTS: [string, number][] = [
  ["understanding", 15], ["recognition", 20], ["retrieval", 20], ["production", 25], ["delayed", 20],
];

export function MasteryMeter({ components }: { components: Record<string, { value: number | null }> }) {
  return (
    <div className="w-full max-w-md">
      <div className="flex h-3 gap-[2px]" role="img"
        aria-label={WEIGHTS.map(([k]) => `${vi.progress.components[k]}: ${
          components[k]?.value == null ? vi.common.noData : `${Math.round(components[k].value!)}%`}`).join(", ")}>
        {WEIGHTS.map(([k, w]) => {
          const v = components[k]?.value;
          return (
            <div key={k} style={{ flexGrow: w }} className={`relative ${v == null ? "hatched" : "bg-rule"}`}>
              {v != null && <div className="absolute inset-y-0 left-0 bg-ink" style={{ width: `${v}%` }} />}
            </div>
          );
        })}
      </div>
      <div className="flex gap-[2px] mt-1 text-s text-ink-muted">
        {WEIGHTS.map(([k, w]) => (
          <div key={k} style={{ flexGrow: w, flexBasis: 0 }} className="min-w-0 truncate">
            {vi.progress.components[k]}
            <br />
            {components[k]?.value == null ? vi.common.noData : `${Math.round(components[k].value!)}%`}
          </div>
        ))}
      </div>
    </div>
  );
}

export function RuledInput({
  value,
  onChange,
  label,
  rows = 3,
  countWords,
  onSubmit,
  autoFocus,
}: {
  value: string;
  onChange: (v: string) => void;
  label: string;
  rows?: number;
  countWords?: boolean;
  onSubmit?: () => void;
  autoFocus?: boolean;
}) {
  const words = value.trim() ? value.trim().split(/\s+/).length : 0;
  return (
    <label className="block max-w-[68ch]">
      <span className="sr-only">{label}</span>
      <textarea
        value={value}
        autoFocus={autoFocus}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={(e) => {
          // Enter submits; Shift+Enter makes a new line (28.7)
          if (e.key === "Enter" && !e.shiftKey && onSubmit) {
            e.preventDefault();
            onSubmit();
          }
        }}
        rows={rows}
        placeholder={label}
        className="ruled block w-full resize-y bg-transparent font-en text-en leading-[28px] [--line:28px] px-1 pt-[2px] rounded-input outline-offset-4 placeholder:text-ink-muted"
        style={{ minHeight: rows * 28 + 4 }}
      />
      {countWords && <span className="text-s text-ink-muted">{vi.ex.words(words)}</span>}
    </label>
  );
}

export function Loading({ error }: { error?: unknown }) {
  return <Muted>{error ? vi.common.loadFailed : vi.common.loading}</Muted>;
}
