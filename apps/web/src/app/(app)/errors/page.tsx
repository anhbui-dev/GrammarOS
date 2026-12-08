"use client";

import { useQuery } from "@tanstack/react-query";
import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { AnnotatedSentence } from "@/components/AnnotatedSentence";
import { ErrorRewrite } from "@/components/ExerciseRunner";
import { Button, H1, Loading, Muted } from "@/components/ui";
import { Sticker } from "@/components/Sticker";
import { type ErrorRow, api } from "@/lib/api";
import { marksFromIssue } from "@/lib/marks";
import { vi } from "@/messages/vi";

export default function ErrorsPage() {
  return (
    <div className="max-w-6xl">
      <H1>{vi.errors.title}</H1>
      <Suspense fallback={<Loading />}>
        <ErrorList />
      </Suspense>
    </div>
  );
}

function ErrorList() {
  const tag = useSearchParams().get("tag");
  const [status, setStatus] = useState<string>("");
  const [limit, setLimit] = useState(50);
  const [practising, setPractising] = useState<string | null>(null);
  const qs = new URLSearchParams({ limit: String(limit), ...(status && { status }), ...(tag && { tag }) });
  const { data, error, refetch } = useQuery({
    queryKey: ["errors", qs.toString()],
    queryFn: () => api<{ items: ErrorRow[]; total: number }>(`/errors?${qs}`),
  });

  return (
    <>
      <div className="mb-6 flex flex-wrap gap-x-5" role="group" aria-label="Lọc theo trạng thái">
        {[["", vi.errors.all], ...Object.entries(vi.errors.status)].map(([k, label]) => (
          <button key={k} type="button" onClick={() => setStatus(k)} aria-pressed={status === k}
            className={`min-h-11 underline-offset-[6px] ${status === k ? "underline decoration-2" : "text-ink-muted hover:text-ink"}`}>
            {label}
          </button>
        ))}
      </div>
      {!data ? <Loading error={error} /> : data.items.length === 0 ? <><Sticker name="search" className="mb-3 size-32" /><Muted>{vi.errors.empty}</Muted></> : (
        <ul className="divide-y divide-rule border-y border-rule">
          {data.items.map((e) => (
            <li key={e.id} className="py-5">
              {practising === e.id ? (
                <ErrorRewrite error={e} onDone={() => { setPractising(null); refetch(); }} />
              ) : (
                <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_17rem]">
                  <div className="min-w-0">
                    <AnnotatedSentence text={e.source_text} animate={false}
                      marks={marksFromIssue(e.source_text, { span: e.source_text, correction: e.corrected_text, certainty: e.certainty, explanation: e.explanation })} />
                    <p className="font-en text-l text-ink-muted">{e.corrected_text}</p>
                    {e.rewrite_sentence && <p className="mt-1"><span className="text-ink-muted">{vi.errors.rewrite}: </span><span className="font-en">{e.rewrite_sentence}</span></p>}
                  </div>
                  <div className="space-y-1">
                    <p className="font-semibold">{e.tag_label}</p>
                    <p className="text-ink-muted">{vi.errors.certainty[e.certainty]}, {vi.errors.status[e.status].toLowerCase()}</p>
                    {e.recurring && <p className="text-red-pen">{vi.errors.recurring(e.occurrences)}</p>}
                    {e.explanation && <p className="text-s">{e.explanation}</p>}
                    <Button variant="text" onClick={() => setPractising(e.id)}>{vi.errors.practice}</Button>
                  </div>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
      {data && data.total > data.items.length && (
        <Button className="mt-4" onClick={() => setLimit((l) => l + 50)}>{vi.errors.more}</Button>
      )}
    </>
  );
}
