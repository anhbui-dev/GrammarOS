"use client";

import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Sticker } from "@/components/Sticker";
import { Button } from "@/components/ui";
import { api } from "@/lib/api";
import { vi } from "@/messages/vi";

type Turn = { role: "user" | "assistant"; content: string };
const t = vi.chat;

/** The model writes light markdown: **bold** and *English examples*. */
function Marked({ text }: { text: string }) {
  return text.split(/(\*\*[^*]+\*\*|\*[^*\n]+\*)/).map((part, i) =>
    part.startsWith("**") && part.endsWith("**") && part.length > 4 ? <strong key={i}>{part.slice(2, -2)}</strong>
      : part.startsWith("*") && part.endsWith("*") && part.length > 2 ? <em key={i} className="font-en">{part.slice(1, -1)}</em>
        : part);
}

/** Floating tutor: answers questions about whatever is on the screen right now. */
export function ChatBubble() {
  const path = usePathname();
  const [open, setOpen] = useState(false);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [q, setQ] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [shownPath, setShownPath] = useState(path);
  const end = useRef<HTMLDivElement>(null);

  // a new page is a new context: start a fresh conversation
  if (shownPath !== path) {
    setShownPath(path);
    setTurns([]);
    setErr("");
  }
  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [turns, busy]);

  async function send() {
    const question = q.trim();
    if (!question || busy) return;
    setBusy(true);
    setErr("");
    setQ("");
    setTurns((h) => [...h, { role: "user", content: question }]);
    try {
      const r = await api<{ answer_vi: string }>("/chat", {
        method: "POST",
        json: {
          question,
          history: turns.slice(-8),
          screen: (document.querySelector("main")?.innerText ?? "").slice(0, 6000),
          grammar_id: path.match(/^\/grammar\/([^/]+)/)?.[1] ?? null,
        },
      });
      setTurns((h) => [...h, { role: "assistant", content: r.answer_vi }]);
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
      setQ(question);
      setTurns((h) => h.slice(0, -1));
    } finally {
      setBusy(false);
    }
  }

  if (!open) {
    return (
      <button type="button" onClick={() => setOpen(true)} aria-label={t.open}
        className="fixed bottom-24 right-4 z-20 flex min-h-14 items-center gap-2 rounded-pop bg-ink px-2 font-semibold text-paper shadow-pop hover:bg-ink/90 md:bottom-6 md:right-6 md:pr-5">
        <Sticker name="wave" className="size-11" />
        <span className="hidden md:inline">{t.bubble}</span>
      </button>
    );
  }
  return (
    <section aria-label={t.title} onKeyDown={(e) => e.key === "Escape" && setOpen(false)}
      className="fixed bottom-24 right-4 z-20 flex max-h-[70dvh] w-[min(26rem,calc(100vw-2rem))] flex-col rounded-pop border border-rule bg-surface shadow-pop md:bottom-6 md:right-6">
      <header className="flex items-center justify-between border-b border-rule px-4">
        <h2 className="font-semibold">{t.title}</h2>
        <Button variant="text" onClick={() => setOpen(false)}>{t.close}</Button>
      </header>
      <div className="min-h-0 flex-1 space-y-3 overflow-y-auto px-4 py-3" aria-live="polite">
        {!turns.length && <p className="text-s text-ink-muted">{t.intro}</p>}
        {turns.map((m, i) => (
          <div key={i} className={m.role === "user" ? "ml-8 rounded-input bg-paper-sunken px-3 py-2" : "mr-4"}>
            <p className="sr-only">{m.role === "user" ? t.you : t.tutor}</p>
            <p className="whitespace-pre-line">{m.role === "user" ? m.content : <Marked text={m.content} />}</p>
          </div>
        ))}
        {busy && <p className="text-s text-ink-muted">{t.thinking}</p>}
        {err && <p className="text-s text-red-pen" role="alert">{err}</p>}
        <div ref={end} />
      </div>
      <form className="border-t border-rule p-3" onSubmit={(e) => { e.preventDefault(); send(); }}>
        <textarea value={q} onChange={(e) => setQ(e.target.value)} rows={2} autoFocus aria-label={t.ask}
          placeholder={t.placeholder} maxLength={1000}
          onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && (e.preventDefault(), send())}
          className="w-full resize-none rounded-input bg-paper-sunken p-2" />
        <div className="mt-2 flex items-center justify-between gap-3">
          <p className="text-s text-ink-muted">{t.note}</p>
          <Button variant="primary" type="submit" disabled={busy || !q.trim()}>{t.send}</Button>
        </div>
      </form>
    </section>
  );
}
