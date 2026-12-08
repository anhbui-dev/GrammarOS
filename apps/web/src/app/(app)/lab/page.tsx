"use client";

import { useState } from "react";
import { ExerciseRunner } from "@/components/ExerciseRunner";
import { Sticker } from "@/components/Sticker";
import { Button, H1, Muted } from "@/components/ui";
import { type Exercise, type Result, api } from "@/lib/api";
import { vi } from "@/messages/vi";

export default function LabPage() {
  const [items, setItems] = useState<Exercise[] | null>(null);
  const [empty, setEmpty] = useState(false);
  const [timed, setTimed] = useState(false);
  const [i, setI] = useState(0);
  const [results, setResults] = useState<Result[]>([]);

  const start = async () => {
    const r = await api<{ items: Exercise[] }>("/lab?n=10");
    setEmpty(r.items.length === 0);
    setItems(r.items);
    setI(0);
    setResults([]);
  };

  const graded = results.filter((r) => r !== "unclear");
  const ok = graded.filter((r) => r !== "incorrect").length;

  return (
    <div className="max-w-6xl">
      <H1>{vi.lab.title}</H1>
      {!items || i >= items.length || empty ? (
        <div className="max-w-[68ch] space-y-4">
          <Muted>{vi.lab.intro}</Muted>
          {empty && <p>{vi.lab.empty}</p>}
          {items && i >= items.length && !empty && (
            <><Sticker name="party" className="pop-in size-32" /><p className="text-l">{vi.lab.done(ok, graded.length)}</p></>
          )}
          <label className="flex min-h-11 items-center gap-3">
            <input type="checkbox" checked={timed} onChange={(e) => setTimed(e.target.checked)} className="size-4 accent-[var(--brand)]" />
            {vi.lab.timed}
          </label>
          <Button variant="primary" onClick={start}>{items ? vi.lab.again : vi.lab.start}</Button>
        </div>
      ) : (
        <>
          <p className="mb-4 text-ink-muted">{vi.review.progress(i + 1, items.length)}</p>
          <ExerciseRunner key={items[i].id + i} exercise={items[i]} context="lab" timed={timed}
            onDone={(d) => { setResults((r) => [...r, d.result]); setI((n) => n + 1); }} />
        </>
      )}
    </div>
  );
}
