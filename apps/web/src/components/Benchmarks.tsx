"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Button, H2, Loading, Muted, RuledInput } from "@/components/ui";
import { api } from "@/lib/api";
import { vi } from "@/messages/vi";

const t = vi.progress.bench;

type Data = {
  items: { id: string; written_at: string; week: number; words: number; capped: boolean; per_100_words: number | null }[];
  next_on: string | null;
  due: boolean;
  prompt: { id: string; text: string } | null;
};

const day = (d: string) => new Date(d).toLocaleDateString("vi-VN");

export function Benchmarks() {
  const { data, error, refetch } = useQuery({ queryKey: ["benchmarks"], queryFn: () => api<Data>("/writing/benchmarks") });
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState("");
  const [err, setErr] = useState("");
  if (!data) return <Loading error={error} />;
  const run = async (key: string, fn: () => Promise<unknown>) => {
    setBusy(key);
    setErr("");
    try {
      await fn();
      await refetch();
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e)); // the text stays in the box
    } finally {
      setBusy("");
    }
  };
  return (
    <section aria-labelledby="bench">
      <H2 id="bench">{t.title}</H2>
      <Muted className="mb-3 max-w-[68ch]">{t.intro}</Muted>
      {!data.items.length ? <Muted>{t.empty}</Muted> : (
        <ul className="max-w-xl divide-y divide-rule border-y border-rule">
          {data.items.map((b) => (
            <li key={b.id} className="flex min-h-11 flex-wrap items-center justify-between gap-3 py-2">
              <span>{t.row(b.week, b.words)}<span className="text-ink-muted"> · {day(b.written_at)}</span></span>
              {b.per_100_words != null ? <span className="tabular-nums">{t.perHundred(b.per_100_words, b.capped)}</span> : (
                <Button disabled={!!busy} onClick={() => run(b.id, () => api(`/writing/benchmarks/${b.id}/count`, { method: "POST" }))}>
                  {busy === b.id ? t.counting : t.count}
                </Button>
              )}
            </li>
          ))}
        </ul>
      )}
      {!data.due && data.next_on && <p className="mt-2 text-ink-muted">{t.next(day(data.next_on))}</p>}
      {data.due && data.prompt && (!open ? <Button className="mt-3" onClick={() => setOpen(true)}>{t.write}</Button> : (
        <div className="mt-4 max-w-[68ch] space-y-3">
          <p className="font-en text-en">{data.prompt.text}</p>
          <RuledInput value={text} onChange={setText} label={t.label} rows={14} countWords />
          <Button variant="primary" disabled={!text.trim() || !!busy}
            onClick={() => run("new", async () => {
              await api("/writing/benchmarks", { method: "POST", json: { prompt_id: data.prompt!.id, text } });
              setOpen(false);
              setText("");
            })}>
            {t.submit}
          </Button>
        </div>
      ))}
      {err && <p role="alert" className="mt-2 text-red-pen">{err}</p>}
    </section>
  );
}
