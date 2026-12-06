"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useParams } from "next/navigation";
import { useState } from "react";
import { AnnotatedSentence } from "@/components/AnnotatedSentence";
import { ExerciseRunner } from "@/components/ExerciseRunner";
import { Button, ContrastPair, H1, H2, H3, Loading, Muted, Prose } from "@/components/ui";
import { type Exercise, type LastAttempt, type Lesson, api } from "@/lib/api";
import { marksFromIssue } from "@/lib/marks";
import { vi } from "@/messages/vi";

export default function LessonPage() {
  const { id } = useParams<{ id: string }>();
  const { data: les, error } = useQuery({ queryKey: ["lesson", id], queryFn: () => api<Lesson>(`/grammar/${id}`) });
  const qc = useQueryClient();
  const [step, setStep] = useState<number | null>(null);
  if (!les) return <Loading error={error} />;
  // keep finished answers in the cached lesson, so switching steps or coming back resumes them
  const save = (exId: string, a: LastAttempt) =>
    qc.setQueryData<Lesson>(["lesson", id], (l) => l && { ...l, last_attempts: { ...l.last_attempts, [exId]: a } });
  const seq = { context: "lesson" as const, last: les.last_attempts, onSave: save };

  // Test before teach (2): start with the diagnostic unless it is done already.
  const current = step ?? (les.state === "not_started" && les.diagnostic.length ? 0 : 1);
  const showTitle = current !== 0; // the diagnostic must not reveal which structure is tested

  return (
    <div className="max-w-6xl">
      <ol className="mb-6 flex flex-wrap gap-x-6 gap-y-1 text-ink-muted" aria-label="Các bước">
        {vi.grammar.steps.map((s, i) => (
          <li key={s}>
            <button type="button" onClick={() => setStep(i)} aria-current={current === i ? "step" : undefined}
              className={`min-h-11 underline-offset-[6px] ${current === i ? "text-ink underline decoration-2" : "hover:text-ink"}`}>
              {i + 1}. {s}
            </button>
          </li>
        ))}
      </ol>
      {showTitle ? <H1>{les.title}</H1> : <H1>{vi.grammar.steps[0]}</H1>}
      {les.review_status !== "published" && showTitle && <p className="-mt-4 mb-6 text-pencil">{vi.common.draft}</p>}

      {current === 0 && (
        <Sequence key="diag" items={les.diagnostic} {...seq} intro={vi.grammar.diagnosticIntro}
          doneText={vi.grammar.diagnosticDone} onFinish={() => setStep(1)} />
      )}
      {current === 1 && <LessonBody les={les} onDone={() => setStep(2)} />}
      {current === 2 && (
        <Sequence key="practice" items={les.practice} {...seq} intro={vi.grammar.practiceIntro}
          doneText={vi.grammar.practiceDone} onFinish={() => setStep(3)} />
      )}
      {current === 3 && (
        <Sequence key="prod" items={les.production} {...seq} intro={vi.grammar.productionIntro}
          doneText={vi.grammar.practiceDone} />
      )}
    </div>
  );
}

function Sequence({ items, context, last, onSave, intro, doneText, onFinish }: {
  items: Exercise[]; context: "lesson"; last: Record<string, LastAttempt>; onSave: (exId: string, a: LastAttempt) => void;
  intro: string; doneText: string; onFinish?: () => void;
}) {
  // resume at the first exercise without a saved answer
  const [i, setI] = useState(() => {
    const k = items.findIndex((e) => !last[e.id]);
    return k < 0 ? items.length : k;
  });
  if (i >= items.length) {
    const results = items.map((e) => last[e.id]?.result).filter(Boolean);
    const ok = results.filter((r) => r === "correct" || r === "correct_alt").length;
    return (
      <div className="max-w-[68ch]">
        <p className="text-l">{doneText} {vi.lab.done(ok, results.filter((r) => r !== "unclear").length)}</p>
        <div className="mt-4 flex flex-wrap gap-4">
          {onFinish && <Button variant="primary" onClick={onFinish}>{vi.common.continue}</Button>}
          <Button onClick={() => setI(0)}>{vi.grammar.reviewDone}</Button>
        </div>
      </div>
    );
  }
  return (
    <div>
      <Muted className="mb-1 max-w-[68ch]">{intro}</Muted>
      <p className="text-s text-ink-muted">{vi.review.progress(i + 1, items.length)}</p>
      <nav aria-label={vi.grammar.itemsNav} className="mb-4 flex flex-wrap gap-1">
        {items.map((e, k) => {
          const r = last[e.id]?.result;
          const mark = !r ? "" : r === "incorrect" ? " ✗" : r === "unclear" ? " ?" : " ✓";
          return (
            <button key={e.id} type="button" onClick={() => setI(k)} aria-current={k === i ? "step" : undefined}
              aria-label={vi.grammar.itemLabel(k + 1, r ? vi.ex.result[r] : vi.grammar.notDone)}
              className={`min-h-11 min-w-11 rounded-btn px-2 tabular-nums ${k === i ? "bg-paper-sunken font-semibold text-ink" : "text-ink-muted hover:text-ink"} ${r === "incorrect" ? "text-red-pen" : ""}`}>
              {k + 1}{mark}
            </button>
          );
        })}
      </nav>
      <ExerciseRunner key={items[i].id} exercise={items[i]} context={context} last={last[items[i].id]}
        onDone={(d) => { onSave(items[i].id, d.saved); setI((n) => n + 1); }} />
    </div>
  );
}

function LessonBody({ les, onDone }: { les: Lesson; onDone: () => void }) {
  const qc = useQueryClient();
  const [done, setDone] = useState(!["not_started", "diagnosed"].includes(les.state));
  const s = les.sections;
  const complete = async () => {
    await api(`/grammar/${les.id}/complete`, { method: "POST" });
    setDone(true);
    qc.invalidateQueries();
  };
  return (
    <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_17rem]">
      <article className="min-w-0">
        <p className="text-s text-ink-muted">{vi.grammar.quickRule}</p>
        <p className="max-w-[68ch] text-l font-semibold">{les.quick_rule}</p>

        <H2>{vi.grammar.coreMeaning}</H2>
        <Prose text={s.core_meaning ?? ""} />
        <H2>{vi.grammar.form}</H2>
        <Prose text={s.form ?? ""} />
        <H2>{vi.grammar.whenToUse}</H2>
        <Prose text={s.when_to_use ?? ""} />
        <H2>{vi.grammar.whenNotToUse}</H2>
        <Prose text={s.when_not_to_use ?? ""} />

        <H2>{vi.grammar.contrast}</H2>
        {les.contrast_pair.a && (
          <ContrastPair a={les.contrast_pair.a} b={les.contrast_pair.b ?? ""}
            question={les.contrast_pair.question ?? vi.grammar.contrastQuestion} />
        )}
        <div className="mt-4"><Prose text={s.contrast ?? ""} /></div>

        <H2>{vi.grammar.examples}</H2>
        <ul className="max-w-[68ch] divide-y divide-rule border-y border-rule">
          {les.examples.map((e) => (
            <li key={e.sentence} className="py-3">
              <p className="font-en text-en">{e.sentence}</p>
              <p className="text-ink-muted">{e.why_it_works}</p>
            </li>
          ))}
        </ul>

        <H2>{vi.grammar.mistakes}</H2>
        <ul className="max-w-[68ch] space-y-4">
          {les.mistakes.map((m) => (
            <li key={m.incorrect}>
              <AnnotatedSentence text={m.incorrect} animate={false}
                marks={marksFromIssue(m.incorrect, { span: m.incorrect.replace(/[.?!]$/, ""), correction: m.correct.replace(/[.?!]$/, ""), explanation: m.explanation })} />
              <p>{m.explanation}</p>
              <p className="text-ink-muted">{vi.grammar.cause}: {m.cause}</p>
            </li>
          ))}
        </ul>

        <div className="mt-10 border-t border-rule pt-6">
          {done ? (
            <>
              <Muted className="mb-4 max-w-[68ch]">{vi.grammar.doneNote}</Muted>
              <Button variant="primary" onClick={onDone}>{vi.common.continue}</Button>
            </>
          ) : (
            <Button variant="primary" onClick={complete}>{vi.grammar.markDone}</Button>
          )}
        </div>
      </article>

      <aside className="space-y-8 lg:border-l lg:border-margin lg:pl-5">
        <div>
          <H3>{vi.grammar.sources}</H3>
          <ul className="space-y-2 text-s">
            {les.sources.map((src) => (
              <li key={src.id}>
                <a href={src.url} target="_blank" rel="noreferrer" className="underline underline-offset-2">{src.title}</a>
                <span className="block text-ink-muted">{src.publisher}, {vi.grammar.verified(src.retrieved_at)}</span>
                <span className="block font-mono text-ink-muted">{src.id}</span>
              </li>
            ))}
          </ul>
          <p className="mt-2 text-s text-ink-muted">{vi.grammar.version(les.content_version)}</p>
        </div>
        <Ask id={les.id} />
        <ReportIssue id={les.id} />
      </aside>
    </div>
  );
}

type Explain = { answer: string; core_rule: string; examples: { sentence: string; why_it_works: string }[];
  confidence: string; sources: { id: string; title: string; url: string }[] };

function Ask({ id }: { id: string }) {
  const [q, setQ] = useState("");
  const [out, setOut] = useState<Explain | null>(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const ask = async () => {
    setBusy(true);
    setErr("");
    try {
      setOut(await api<Explain>(`/grammar/${id}/explain`, { method: "POST", json: q.trim() ? { question: q } : {} }));
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  return (
    <div>
      <H3>{vi.grammar.ask}</H3>
      <textarea value={q} onChange={(e) => setQ(e.target.value)} rows={3} placeholder={vi.grammar.askPlaceholder}
        aria-label={vi.grammar.ask} className="w-full rounded-input bg-paper-sunken p-2" />
      <Button onClick={ask} disabled={busy} className="mt-2">{vi.grammar.askSubmit}</Button>
      {err && <p className="mt-2 text-s text-red-pen" role="alert">{err}</p>}
      {out && (
        <div className="mt-3 space-y-2">
          <p>{out.answer}</p>
          {out.examples?.map((e) => (
            <p key={e.sentence}><span className="font-en">{e.sentence}</span> <span className="text-ink-muted">{e.why_it_works}</span></p>
          ))}
          <p className="text-s text-ink-muted">
            {vi.ex.aiNote} {out.sources.map((s) => s.title).join(", ")}
          </p>
        </div>
      )}
    </div>
  );
}

function ReportIssue({ id }: { id: string }) {
  const [open, setOpen] = useState(false);
  const [note, setNote] = useState("");
  const [sent, setSent] = useState(false);
  if (sent) return <p className="text-s text-ink-muted">{vi.grammar.reportSent}</p>;
  if (!open) return <Button variant="text" className="text-s" onClick={() => setOpen(true)}>{vi.grammar.reportIssue}</Button>;
  return (
    <div>
      <textarea value={note} onChange={(e) => setNote(e.target.value)} rows={3} placeholder={vi.grammar.reportPlaceholder}
        aria-label={vi.grammar.reportIssue} className="w-full rounded-input bg-paper-sunken p-2" />
      <Button className="mt-2" disabled={!note.trim()} onClick={async () => {
        await api("/reports", { method: "POST", json: { kind: "content_issue", ref_id: id, note } });
        setSent(true);
      }}>{vi.grammar.sendReport}</Button>
    </div>
  );
}
