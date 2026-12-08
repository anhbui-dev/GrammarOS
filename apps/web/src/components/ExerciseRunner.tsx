"use client";

import { useEffect, useRef, useState } from "react";
import { AnnotatedSentence } from "@/components/AnnotatedSentence";
import { Sticker } from "@/components/Sticker";
import { Button, RuledInput, StatusLabel, Timer } from "@/components/ui";
import { type Answer, type AttemptOut, type Exercise, type Feedback, type LastAttempt, type Result, api } from "@/lib/api";
import { marksFromIssue, marksFromIssues } from "@/lib/marks";
import { play } from "@/lib/sound";
import { vi } from "@/messages/vi";

type Ctx = "lesson" | "lab" | "review" | "placement" | "stage_test";
export type Done = { result: Result; saved: LastAttempt };
type Review = { itemId: string; nextIn: Record<string, string> };

const STATUS: Record<Result, "ok" | "bad" | "unsure"> = {
  correct: "ok", correct_alt: "ok", incorrect: "bad", unclear: "unsure",
};

/** The verdict, with a sticker and a soft tint. The words and mark inside carry the meaning on their own. */
function Verdict({ out }: { out: AttemptOut }) {
  const good = out.result === "correct" || out.result === "correct_alt";
  const mood = out.feedback.ai_failed ? "oops" : good ? "cheer" : out.result === "incorrect" ? "think" : "read";
  return (
    <div className={`mt-5 flex max-w-[68ch] items-center gap-4 rounded-pop px-4 py-3 ${good ? "bg-ok-soft" : "bg-warn-soft"}`}>
      <Sticker name={mood} className="pop-in size-20" />
      <StatusLabel kind={STATUS[out.result]}>{vi.ex.result[out.result]}</StatusLabel>
    </div>
  );
}

const chime = (result: Result) => {
  if (result !== "unclear") play(result === "incorrect" ? "no" : "ok");
};

export function ExerciseRunner({
  exercise: ex,
  context,
  review,
  timed,
  last,
  onDone,
}: {
  exercise: Exercise;
  context: Ctx;
  review?: Review;
  timed?: boolean;
  /** A saved attempt to reopen with, instead of a blank exercise. */
  last?: LastAttempt;
  onDone: (d: Done) => void;
}) {
  const [response, setResponse] = useState(last?.response ?? (ex.type === "error_correction" ? ex.sentence ?? "" : ""));
  const [hints, setHints] = useState<string[]>([]);
  const [tryNo, setTryNo] = useState(last ? 2 : 1);
  const [out, setOut] = useState<AttemptOut | null>(last ?? null);
  const [answer, setAnswer] = useState<Answer | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const started = useRef(0);
  useEffect(() => {
    started.current = Date.now();
  }, [ex.id, tryNo]);

  const canSubmit = response.trim().length > 0 && !busy && !out;

  // multiple choice also answers to the number keys; once answered, 1-4 belong to the review rating
  useEffect(() => {
    if (ex.type !== "mcq" || out) return;
    const onKey = (e: KeyboardEvent) => {
      const typing = e.target instanceof HTMLTextAreaElement || (e.target instanceof HTMLInputElement && e.target.type !== "radio");
      const option = ex.options[Number(e.key) - 1];
      if (option && !typing && !e.ctrlKey && !e.metaKey && !e.altKey) setResponse(option);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [ex, out]);

  async function submit() {
    if (!canSubmit) return;
    setBusy(true);
    setErr("");
    try {
      const r = await api<AttemptOut>(`/exercises/${encodeURIComponent(ex.id)}/attempts`, {
        method: "POST",
        json: { response, latency_ms: Date.now() - started.current, hint_level: hints.length, try_no: tryNo, context },
      });
      setOut(r);
      chime(r.result);
      if (r.result === "unclear" || ex.type === "concept") await reveal(); // self-assessment needs the model
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  async function reveal() {
    setAnswer(await api<Answer>(`/exercises/${encodeURIComponent(ex.id)}/answer`));
  }

  async function hint(level: number) {
    const r = await api<{ text: string }>(`/exercises/${encodeURIComponent(ex.id)}/hint`, {
      method: "POST", json: { level },
    });
    setHints((h) => [...h, r.text]);
  }

  function retry() {
    setOut(null);
    setAnswer(null);
    setTryNo((n) => n + 1);
  }

  const feedback = out?.feedback;
  const note = hints.length > 0;
  const margin = context !== "placement" && context !== "stage_test"; // tests give no hints
  const noRetry = context === "placement" || context === "stage_test";

  return (
    <section className={`grid gap-6 ${margin ? "lg:grid-cols-[minmax(0,1fr)_17rem]" : ""}`}>
      <div className="min-w-0">
        <Prompt ex={ex} />
        {ex.ai && <p className="mt-1 text-s text-ink-muted">{vi.ex.aiPrompt}</p>}
        <div className="mt-4">
          {ex.type === "mcq" ? (
            <fieldset className="max-w-[68ch] space-y-2" disabled={!!out}>
              <legend className="sr-only">{ex.prompt}</legend>
              {ex.options.map((o, n) => {
                const picked = response === o;
                const look = !picked ? "border-rule hover:border-ink-muted"
                  : !out ? "border-ink" : out.result === "incorrect" ? "shake border-red-pen bg-warn-soft" : "border-green-pen bg-ok-soft";
                return (
                  <label key={o} className={`flex min-h-14 cursor-pointer items-center gap-3 rounded-btn border-2 bg-surface px-4 font-en text-en ${look}`}>
                    <input type="radio" name={ex.id} value={o} checked={picked} className="size-4 accent-[var(--ink)]"
                      onChange={() => setResponse(o)}
                      onKeyDown={(e) => e.key === "Enter" && (e.preventDefault(), submit())} />
                    <span className="min-w-0 flex-1">{o}</span>
                    <kbd aria-hidden="true" className="hidden size-6 place-items-center rounded-input border border-rule font-ui text-s text-ink-muted sm:grid">{n + 1}</kbd>
                  </label>
                );
              })}
            </fieldset>
          ) : ex.type === "gap_fill" ? (
            <label className="block max-w-xs">
              <span className="sr-only">{vi.ex.gapHere}</span>
              <input value={response} disabled={!!out} onChange={(e) => setResponse(e.target.value)} autoFocus
                onKeyDown={(e) => e.key === "Enter" && submit()} placeholder={vi.ex.gapHere}
                className="w-full border-b border-ink-muted bg-transparent font-en text-en py-1 outline-offset-4" />
            </label>
          ) : out ? null : (
            <RuledInput value={response} onChange={setResponse} onSubmit={submit} autoFocus
              rows={10}
              label={ex.type === "error_correction" ? vi.ex.fixHere : vi.ex.writeHere} />
          )}
        </div>

        {/* learner's own sentence, marked up */}
        {out && !["mcq", "gap_fill"].includes(ex.type) && (
          <div className="mt-4">
            <p className="text-s text-ink-muted">{vi.ex.yourSentence}</p>
            <AnnotatedSentence text={response}
              marks={marksFromIssues(response, (feedback?.issues ?? []).map((i) => ({ ...i, explanation: i.explanation_vi })))} />
          </div>
        )}

        {timed && !out && ex.type === "production" && (
          <div className="mt-2"><Timer seconds={60} onEnd={submit} /></div>
        )}

        {out && <Verdict out={out} />}
        <div className="mt-5 flex flex-wrap items-center gap-x-6 gap-y-2">
          {!out && <Button variant="primary" onClick={submit} disabled={!canSubmit}>{vi.ex.check}</Button>}
          {(out?.result === "incorrect" || out?.feedback.ai_failed) && !answer && context !== "placement" && (
            <>
              {!noRetry && <Button onClick={retry}>{vi.ex.tryAgain}</Button>}
              <Button variant="text" onClick={reveal}>{vi.ex.showAnswer}</Button>
            </>
          )}
          {out && out.result !== "incorrect" && !answer && context !== "placement" && ex.type !== "mcq" && (
            <Button variant="text" onClick={reveal}>{vi.ex.showAnswer}</Button>
          )}
          {out && out === last && out.result !== "incorrect" && !out.feedback.ai_failed && (
            <Button variant="text" onClick={retry}>{vi.ex.redo}</Button>
          )}
        </div>
        {feedback?.message && <p className="mt-3 max-w-[68ch] text-ink-muted">{feedback.message}</p>}
        {err && <p className="mt-3 text-red-pen" role="alert">{err}</p>}

        {feedback?.ai_generated && (
          <div className="mt-4 max-w-[68ch]"><FeedbackNote fb={feedback} attemptId={out!.attempt_id} /></div>
        )}
        {answer && <AnswerPanel a={answer} type={ex.type} />}

        {out && (
          <div className="mt-6">
            {review ? (
              <ReviewRating itemId={review.itemId} attemptId={out.attempt_id} cap={out.max_rating}
                nextIn={review.nextIn} onRated={() => onDone({ result: out.result, saved: { ...out, response } })} />
            ) : (
              <Button variant="primary" onClick={() => onDone({ result: out.result, saved: { ...out, response } })}>{vi.ex.next}</Button>
            )}
          </div>
        )}
      </div>

      {margin && (hints.length > 0 || (!out && ex.hint_count > 0)) && (
        <aside className={`lg:border-l lg:border-margin lg:pl-5 text-m ${note ? "" : "max-lg:hidden"}`}>
          {!out && ex.hint_count > 0 && <HintLadder count={ex.hint_count} used={hints.length} onHint={hint} />}
          {hints.map((h, i) => (
            <p key={i} className="mt-3"><span className="text-ink-muted">{vi.ex.hints[i]}: </span>{h}</p>
          ))}
        </aside>
      )}
    </section>
  );
}

function Prompt({ ex }: { ex: Exercise }) {
  if (ex.type === "mcq" || ex.type === "gap_fill") {
    const [before, after] = ex.prompt.split("___");
    return (
      <p className="font-en text-en max-w-[68ch]">
        {before}
        {after !== undefined && <span className="inline-block w-20 border-b-2 border-ink-muted align-baseline" aria-label="chỗ trống" />}
        {after}
      </p>
    );
  }
  return (
    <div className="max-w-[68ch]">
      <p className="text-l">{ex.prompt}</p>
      {ex.sentence && <AnnotatedSentence text={ex.sentence} animate={false} />}
    </div>
  );
}

function AnswerPanel({ a, type }: { a: Answer; type: Exercise["type"] }) {
  const main = type === "production" || type === "concept" ? a.model_answer : a.answer;
  return (
    <div className="mt-5 max-w-[68ch] border-t border-rule pt-4">
      <p className="text-s text-ink-muted">{type === "production" || type === "concept" ? vi.ex.modelAnswer : vi.ex.answer}</p>
      <p className={type === "concept" ? "text-l" : "font-en text-en"}>{main}</p>
      {a.accepted_answers.length > 0 && (
        <>
          <p className="mt-2 text-s text-ink-muted">{vi.ex.alsoAccepted}</p>
          <ul className="font-en text-l">{a.accepted_answers.map((x) => <li key={x}>{x}</li>)}</ul>
        </>
      )}
      {a.explanation && <p className="mt-2 text-l">{a.explanation}</p>}
    </div>
  );
}

function HintLadder({ count, used, onHint }: { count: number; used: number; onHint: (l: number) => void }) {
  if (used >= count) return null;
  return (
    <div>
      <Button variant="text" onClick={() => onHint(used + 1)}>{vi.ex.hints[used]}</Button>
      <p className="text-s text-ink-muted">{vi.ex.hintEffect[used]}</p>
    </div>
  );
}

function Naturalness({ n }: { n: NonNullable<Feedback["naturalness"]> }) {
  const t = vi.ex.natural;
  return (
    <div className="space-y-2 border-t border-rule pt-3">
      <p className="text-s font-semibold">
        {t.title}: <span className={n.level === "natural" ? "" : "text-pencil"}>{t.level[n.level]}</span>
      </p>
      <p>{n.comment_vi}</p>
      {n.better && (
        <div>
          <p className="text-s text-ink-muted">{t.better}</p>
          <p className="font-en">{n.better}</p>
        </div>
      )}
      {!!n.tips_vi.length && (
        <div>
          <p className="text-s text-ink-muted">{t.tips}</p>
          <ul className="list-disc space-y-1 pl-5">{n.tips_vi.map((x) => <li key={x}>{x}</li>)}</ul>
        </div>
      )}
    </div>
  );
}

function FeedbackNote({ fb, attemptId }: { fb: Feedback; attemptId: string }) {
  const [sent, setSent] = useState(false);
  return (
    <div className="mt-2 space-y-3">
      {fb.issues?.map((i, k) => (
        <div key={k}>
          <p className={`text-s font-semibold ${i.certainty === "error" ? "text-red-pen" : "text-pencil"}`}>
            {i.certainty === "error" ? vi.errors.certainty.error : i.certainty === "unnatural" ? vi.ex.suggestion : vi.ex.needsContext}
            {": "}<span className="font-en font-normal italic">{i.span}</span> → <span className="font-en font-normal italic">{i.correction}</span>
          </p>
          <p>{i.explanation_vi}</p>
          {i.rule_id && <p className="font-mono text-s text-ink-muted">{i.rule_id}</p>}
        </div>
      ))}
      {fb.praise_vi && <p>{fb.praise_vi}</p>}
      {fb.naturalness && <Naturalness n={fb.naturalness} />}
      {!!fb.alternatives_ok?.length && (
        <div>
          <p className="text-s text-ink-muted">{vi.ex.alternatives}</p>
          {fb.alternatives_ok.map((a) => <p key={a} className="font-en">{a}</p>)}
        </div>
      )}
      <p className="text-s text-ink-muted">
        {vi.ex.aiNote}{" "}
        {fb.sources?.map((s, i) => (
          <span key={s.id}>{i > 0 && ", "}<a href={s.url} target="_blank" rel="noreferrer" className="underline">{s.title}</a></span>
        ))}
      </p>
      {sent ? <p className="text-s text-ink-muted">{vi.ex.aiWrongSent}</p> : (
        <Button variant="text" className="text-s" onClick={async () => {
          await api("/reports", { method: "POST", json: { kind: "ai_wrong", ref_id: attemptId, payload: fb } });
          setSent(true);
        }}>{vi.ex.aiWrong}</Button>
      )}
    </div>
  );
}

export function ReviewRating({
  itemId,
  attemptId,
  cap,
  nextIn,
  onRated,
}: {
  itemId: string;
  attemptId: string;
  cap: number;
  nextIn: Record<string, string>;
  onRated: () => void;
}) {
  const [busy, setBusy] = useState(false);
  const rate = async (r: number) => {
    if (busy || r > cap) return;
    setBusy(true);
    await api(`/review/${itemId}/rate`, { method: "POST", json: { rating: r, attempt_id: attemptId } });
    onRated();
  };
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const n = Number(e.key);
      if (n >= 1 && n <= 4 && !(e.target instanceof HTMLTextAreaElement || e.target instanceof HTMLInputElement)) rate(n);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });
  return (
    <div>
      <p className="mb-2">{vi.rating.prompt} <span className="text-s text-ink-muted">{vi.rating.keys}</span></p>
      <div className="flex flex-wrap gap-2">
        {vi.rating.labels.map((label, i) => (
          <Button key={label} variant={i + 1 === Math.min(3, cap) ? "primary" : "quiet"} disabled={busy || i + 1 > cap}
            onClick={() => rate(i + 1)} className="flex flex-col items-start py-1 leading-tight">
            <span>{i + 1}. {label}</span>
            <span className="text-s opacity-80">{vi.rating.nextIn(nextIn[String(i + 1)] ?? "")}</span>
          </Button>
        ))}
      </div>
      {cap < 4 && <p className="mt-2 text-s text-ink-muted">{vi.rating.capped}</p>}
    </div>
  );
}

export function ErrorRewrite({
  error,
  review,
  onDone,
}: {
  error: { id: string; source_text: string; corrected_text: string; tag_label: string; explanation: string };
  review?: Review;
  onDone: () => void;
}) {
  const [text, setText] = useState("");
  const [out, setOut] = useState<AttemptOut | null>(null);
  const [busy, setBusy] = useState(false);
  const started = useRef(0);
  useEffect(() => {
    started.current = Date.now();
  }, []);
  const submit = async () => {
    if (!text.trim() || busy) return;
    setBusy(true);
    try {
      const r = await api<AttemptOut>(`/errors/${error.id}/rewrite`, {
        method: "POST", json: { sentence: text, latency_ms: Date.now() - started.current },
      });
      setOut(r);
      chime(r.result);
    } finally {
      setBusy(false);
    }
  };
  const oldMarks = marksFromIssue(error.source_text, { span: error.source_text, correction: error.corrected_text });
  return (
    <section className="min-w-0 max-w-[68ch]">
        <p className="text-s text-ink-muted">{vi.errorItem.old}: {error.tag_label}</p>
        <AnnotatedSentence text={error.source_text} marks={oldMarks} animate={false} />
        <p className="mt-4 text-l">{vi.errorItem.task}</p>
        {out ? (
          <AnnotatedSentence text={text}
            marks={marksFromIssues(text, (out.feedback.issues ?? []).map((i) => ({ ...i, explanation: i.explanation_vi })))} />
        ) : (
          <RuledInput value={text} onChange={setText} onSubmit={submit} label={vi.ex.writeHere} rows={10} autoFocus />
        )}
        {out && <Verdict out={out} />}
        {!out && (
          <div className="mt-5">
            <Button variant="primary" onClick={submit} disabled={!text.trim() || busy}>{vi.errorItem.submit}</Button>
          </div>
        )}
        {out?.feedback.message && <p className="mt-3 text-ink-muted">{out.feedback.message}</p>}
        {out && (
          // the explanation sits under the answer, read before rating, not in a side column
          <div className="mt-6 border-t border-rule pt-4">
            <p className="text-s text-ink-muted">{vi.errorItem.fixed}</p>
            <p className="font-en text-l">{error.corrected_text}</p>
            {error.explanation && <p className="mt-2">{error.explanation}</p>}
            {out.feedback.ai_generated && <FeedbackNote fb={out.feedback} attemptId={out.attempt_id} />}
          </div>
        )}
        {out && (
          <div className="mt-6">
            {review ? (
              <ReviewRating itemId={review.itemId} attemptId={out.attempt_id} cap={out.max_rating} nextIn={review.nextIn}
                onRated={onDone} />
            ) : (
              <Button variant="primary" onClick={onDone}>{vi.common.continue}</Button>
            )}
          </div>
        )}
    </section>
  );
}
