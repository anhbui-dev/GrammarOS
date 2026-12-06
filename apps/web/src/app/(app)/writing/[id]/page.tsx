"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { AnnotatedSentence } from "@/components/AnnotatedSentence";
import { GuideLanguage, GuideList, GuideSteps, GuideStructure, StepTip } from "@/components/MethodGuide";
import { Task1Visual } from "@/components/Task1Visual";
import { Button, H1, H2, H3, Loading, Muted, RuledInput } from "@/components/ui";
import { type Draft, type Issue2, ApiError, api } from "@/lib/api";
import { type Mark, marksFromIssue } from "@/lib/marks";
import { vi } from "@/messages/vi";

const t = vi.writing;
const m = vi.writing.method;
/** Task 1 and letters plan by the guide's parts (intro, overview, ...), not by argument paragraphs. */
const byParts = (d: Draft) => d.task === "task1" && d.mode === "essay" && !!d.guide?.structure?.length;
const box = "w-full rounded-input border border-rule bg-paper-sunken px-3 py-2";
const PLAN_KEYS = ["topic_sentence", "explanation", "mechanism", "example", "link_back"] as const;
type Patch = Partial<Pick<Draft, "analysis" | "ideas" | "stance" | "plan" | "text">>;

export default function StudioPage() {
  const { id } = useParams<{ id: string }>();
  const { data, error } = useQuery({ queryKey: ["draft", id], queryFn: () => api<Draft>(`/writing/drafts/${id}`), staleTime: Infinity });
  if (!data) return <Loading error={error} />;
  return <Studio key={id} initial={data} />;
}

function Studio({ initial }: { initial: Draft }) {
  const router = useRouter();
  const [d, setD] = useState(initial);
  const [step, setStep] = useState(initial.checked_at ? 4 : initial.text ? 3 : 0);
  const [saving, setSaving] = useState(false);
  const pending = useRef<Patch>({});
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);

  const flush = async () => {
    clearTimeout(timer.current);
    const body = pending.current;
    pending.current = {};
    if (!Object.keys(body).length) return;
    setSaving(true);
    const fresh = await api<Draft>(`/writing/drafts/${d.id}`, { method: "PUT", json: body });
    setD((cur) => ({ ...cur, words: fresh.words, feedback: fresh.feedback }));
    setSaving(false);
  };
  // edits show at once; the server copy is saved 800 ms after typing stops
  const update = (p: Patch) => {
    setD((cur) => ({ ...cur, ...p }));
    pending.current = { ...pending.current, ...p };
    clearTimeout(timer.current);
    timer.current = setTimeout(flush, 800);
  };
  useEffect(() => () => clearTimeout(timer.current), []);

  const go = async (s: number) => {
    await flush();
    setStep(s);
  };
  const remove = async () => {
    if (!confirm(t.confirmDelete)) return;
    await api(`/writing/drafts/${d.id}`, { method: "DELETE" });
    router.push("/writing");
  };

  return (
    <div className="max-w-6xl">
      <p className="mb-2"><Link href="/writing" className="text-ink-muted underline underline-offset-4">{t.title}</Link></p>
      <H1>{d.mode === "paragraph" ? t.paragraph : `${d.task === "task1" ? t.task1 : t.task2}${d.kind ? ` · ${t.kinds[d.kind] ?? d.kind}` : ""}`}</H1>
      <p className="-mt-2 mb-2 max-w-[68ch] whitespace-pre-line font-en text-en">{d.prompt_text}</p>
      {d.visual && <Task1Visual v={d.visual} />}
      {d.cluster && <Muted className="mb-4">{t.fromIdea} <span className="font-en">{d.cluster.claim}</span></Muted>}

      <ol className="mb-6 flex flex-wrap gap-x-6 gap-y-1 text-ink-muted" aria-label="Các bước">
        {t.steps.map((s, i) => (
          <li key={s}>
            <button type="button" onClick={() => go(i)} aria-current={step === i ? "step" : undefined}
              className={`min-h-11 underline-offset-[6px] ${step === i ? "text-ink underline decoration-2" : "hover:text-ink"}`}>
              {i + 1}. {s}
            </button>
          </li>
        ))}
      </ol>

      {step === 0 && <Analysis d={d} update={update} />}
      {step === 1 && <Ideas d={d} setD={setD} update={update} flush={flush} />}
      {step === 2 && <Plan d={d} update={update} />}
      {step === 3 && <Write d={d} update={update} />}
      {step === 4 && <Feedback d={d} setD={setD} update={update} flush={flush} />}

      <div className="mt-8 flex flex-wrap items-center gap-3">
        {step > 0 && <Button onClick={() => go(step - 1)}>{t.prev}</Button>}
        {step < 4 && <Button variant="primary" onClick={() => go(step + 1)}>{t.next}</Button>}
        <span className="text-s text-ink-muted" aria-live="polite">{saving ? t.saving : t.autosaved}</span>
      </div>
      <Button variant="text" className="mt-10 text-s text-red-pen" onClick={remove}>{t.delete}</Button>
    </div>
  );
}

type StepProps = { d: Draft; update: (p: Patch) => void };

function Analysis({ d, update }: StepProps) {
  return (
    <div className="max-w-[68ch] space-y-4">
      {d.guide && (
        <StepTip title={`${m.thisKind}: ${d.guide.title_vi}`}>
          <p>{d.guide.summary_vi}</p>
          <GuideSteps g={d.guide} />
          <Link href={`/writing/method#${d.guide.id}`} className="text-s underline underline-offset-4">{m.open}</Link>
        </StepTip>
      )}
      <p>{t.analysisIntro}</p>
      {Object.entries(t.analysis).map(([k, label]) => (
        <label key={k} className="block">
          <span className="mb-1 block">{label}</span>
          <textarea rows={2} className={box} value={d.analysis[k] ?? ""}
            onChange={(e) => update({ analysis: { ...d.analysis, [k]: e.target.value } })} />
        </label>
      ))}
    </div>
  );
}

function Ideas({ d, setD, update, flush }: StepProps & { setD: (d: Draft) => void; flush: () => Promise<void> }) {
  const [text, setText] = useState(d.ideas.join("\n"));
  const [busy, setBusy] = useState(false);
  const hint = async () => {
    setBusy(true);
    await flush();
    setD(await api<Draft>(`/writing/drafts/${d.id}/brainstorm-hint`, { method: "POST" }));
    setBusy(false);
  };
  return (
    <div className="max-w-[68ch] space-y-4">
      {d.guide?.tips_vi?.length ? <StepTip title={m.tips}><GuideList items={d.guide.tips_vi} title="" /></StepTip> : null}
      <p>{d.task === "task1" ? (d.kind === "letter" ? m.letterIdeas : m.task1Ideas) : t.ideasIntro}</p>
      <label className="block">
        <span className="sr-only">{t.ideasLabel}</span>
        <textarea rows={6} className={box} placeholder={t.ideasLabel} value={text}
          onChange={(e) => { setText(e.target.value); update({ ideas: e.target.value.split("\n") }); }} />
      </label>
      {d.task === "task2" && d.hint_level === 0 && <Button variant="text" onClick={hint} disabled={busy}>{busy ? vi.common.loading : t.stuck}</Button>}
      {d.hints.questions && (
        <div>
          <p className="text-s text-ink-muted">{d.hints.ai_generated ? t.questionsAi : t.questionsFixed}</p>
          <ul className="list-disc space-y-1 pl-6">{d.hints.questions.map((q) => <li key={q.question_vi}>{q.question_vi}</li>)}</ul>
        </div>
      )}
      {d.hint_level === 1 && <Button variant="text" onClick={hint} disabled={busy}>{t.showKb}</Button>}
      {d.kb_ideas.length > 0 && (
        <div>
          <p className="text-s text-ink-muted">{t.kbIdeas}</p>
          <ul className="list-disc space-y-1 pl-6 font-en">
            {d.kb_ideas.map((k) => <li key={k.id}><Link href={`/knowledge/${k.topic_id}#c-${k.id}`} className="underline decoration-rule underline-offset-4">{k.claim}</Link></li>)}
          </ul>
        </div>
      )}
      <label className="block">
        <span className="mb-1 block">{d.task === "task2" ? t.stance : d.kind === "letter" ? m.letterTone : m.task1Overview}</span>
        <span className="mb-1 block text-s text-ink-muted">{d.task === "task2" ? t.stanceHelp : d.kind === "letter" ? m.letterToneHelp : m.task1OverviewHelp}</span>
        <textarea rows={2} className={box} value={d.stance} onChange={(e) => update({ stance: e.target.value })} />
      </label>
    </div>
  );
}

function Plan({ d, update }: StepProps) {
  const set = (i: number, k: string, v: string) => update({ plan: d.plan.map((p, j) => (j === i ? { ...p, [k]: v } : p)) });
  if (byParts(d)) {
    const parts = d.guide!.structure!;
    const setNote = (i: number, v: string) =>
      update({ plan: parts.map((_, j) => ({ ...(d.plan[j] ?? {}), notes: j === i ? v : (d.plan[j]?.notes ?? "") })) });
    return (
      <div className="max-w-[68ch] space-y-6">
        <p>{m.planByGuide}</p>
        {parts.map((s, i) => (
          <label key={s.part} className="block">
            <span className="mb-1 block font-semibold">{i + 1}. {s.part}</span>
            <span className="mb-1 block text-s text-ink-muted">{s.how_vi}</span>
            {s.example && <span className="mb-1 block font-en text-s text-ink-muted">{m.example}: {s.example}</span>}
            <textarea rows={2} className={`${box} font-en`} value={d.plan[i]?.notes ?? ""} onChange={(e) => setNote(i, e.target.value)} />
          </label>
        ))}
      </div>
    );
  }
  return (
    <div className="max-w-[68ch] space-y-6">
      {d.guide && <StepTip title={m.structure}><GuideStructure g={d.guide} /></StepTip>}
      <p>{t.planIntro}</p>
      {d.cluster && d.cluster.planning_frame.length > 0 && (
        <div>
          <p className="text-s text-ink-muted">{t.frameFromKb}</p>
          <ol className="list-decimal pl-6">{d.cluster.planning_frame.map((f) => <li key={f}>{f}</li>)}</ol>
        </div>
      )}
      {d.plan.map((p, i) => (
        <fieldset key={i} className="space-y-3 border-t border-rule pt-4">
          <legend className="pr-2 font-semibold">{t.para(i + 1)}</legend>
          {PLAN_KEYS.map((k) => (
            <label key={k} className="block">
              <span className="mb-1 block text-s text-ink-muted">{t.plan[k]}</span>
              <textarea rows={2} className={`${box} font-en`} value={p[k] ?? ""} onChange={(e) => set(i, k, e.target.value)} />
            </label>
          ))}
          {d.plan.length > 1 && (
            <Button variant="text" className="text-s" onClick={() => update({ plan: d.plan.filter((_, j) => j !== i) })}>{t.removePara}</Button>
          )}
        </fieldset>
      ))}
      {d.mode === "essay" && d.plan.length < 8 && (
        <Button onClick={() => update({ plan: [...d.plan, Object.fromEntries(PLAN_KEYS.map((k) => [k, ""]))] })}>{t.addPara}</Button>
      )}
    </div>
  );
}

function PlanAside({ d }: { d: Draft }) {
  const filled = d.plan.filter((p) => Object.values(p).some((v) => v.trim()));
  if (!filled.length && !d.stance) return null;
  return (
    <aside className="text-s lg:sticky lg:top-8 lg:self-start" aria-label={t.planAside}>
      <p className="mb-2 font-semibold">{t.planAside}</p>
      {d.stance && <p className="mb-2">{d.stance}</p>}
      {filled.map((p, i) => (
        <div key={i} className="mb-3 border-l-2 border-margin pl-3">
          <p className="text-ink-muted">{byParts(d) ? d.guide!.structure![d.plan.indexOf(p)]?.part : t.para(i + 1)}</p>
          {[...PLAN_KEYS, "notes"].filter((k) => p[k]?.trim()).map((k) => <p key={k} className="font-en">{p[k]}</p>)}
        </div>
      ))}
    </aside>
  );
}

function Write({ d, update }: StepProps) {
  const words = d.text.trim() ? d.text.trim().split(/\s+/).length : 0;
  return (
    <div className="grid gap-8 lg:grid-cols-[minmax(0,68ch)_1fr]">
      <div>
        <RuledInput value={d.text} onChange={(v) => update({ text: v })} label={t.textLabel} rows={d.mode === "paragraph" ? 8 : 16} autoFocus />
        <p className={`text-s ${words < d.min_words ? "text-ink-muted" : "text-green-pen"}`}>{t.words(words)} · {t.minWords(d.min_words)}</p>
      </div>
      <div className="space-y-6">
        <PlanAside d={d} />
        {d.guide?.language?.length ? (
          <details className="text-s">
            <summary className="min-h-11 cursor-pointer py-2 font-semibold">{m.language}</summary>
            <GuideLanguage g={d.guide} />
          </details>
        ) : null}
      </div>
    </div>
  );
}

// Before the learner revises, marks show where and why, not the fix (PRD 3D step 8).
function issueMarks(text: string, issues: Issue2[], revealed: boolean): Mark[] {
  const marks: Mark[] = [];
  for (const i of issues) {
    if (revealed && i.correction) marks.push(...marksFromIssue(text, { ...i, correction: i.correction, explanation: i.explanation_vi }));
    else {
      const at = text.indexOf(i.span);
      if (at >= 0) marks.push({ start: at, end: at + i.span.length, kind: i.certainty === "error" ? "replace" : "unnatural", label: i.explanation_vi });
    }
  }
  return marks.sort((a, b) => a.start - b.start);
}

function Feedback({ d, setD, update, flush }: StepProps & { setD: (d: Draft) => void; flush: () => Promise<void> }) {
  const [busy, setBusy] = useState<"" | "grammar" | "rubric">("");
  const [err, setErr] = useState("");
  const g = d.feedback.grammar;
  const r = d.feedback.rubric;

  const run = async (kind: "grammar" | "rubric") => {
    setBusy(kind);
    setErr("");
    try {
      await flush();
      setD(await api<Draft>(`/writing/drafts/${d.id}/check`, { method: "POST", json: { kind } }));
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy("");
    }
  };
  const reveal = async () => {
    setErr("");
    try {
      await flush();
      setD(await api<Draft>(`/writing/drafts/${d.id}/reveal`, { method: "POST" }));
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    }
  };
  const [checked, setChecked] = useState<string[]>([]);
  const words = d.text.trim() ? d.text.trim().split(/\s+/).length : 0;
  const revised = g ? d.text.trim() !== g.text.trim() : false;

  return (
    <div className="max-w-[68ch] space-y-4">
      {d.guide?.mistakes_vi?.length ? (
        <StepTip title={m.checklist}>
          <p className="text-s text-ink-muted">{m.checklistHelp}</p>
          <ul className="space-y-1">
            {d.guide.mistakes_vi.map((x) => (
              <li key={x}>
                <label className="flex min-h-11 items-start gap-3 py-1">
                  <input type="checkbox" className="mt-1.5" checked={checked.includes(x)}
                    onChange={(e) => setChecked(e.target.checked ? [...checked, x] : checked.filter((c) => c !== x))} />
                  <span>{x}</span>
                </label>
              </li>
            ))}
          </ul>
        </StepTip>
      ) : null}
      <div className="flex flex-wrap gap-3">
        <Button variant="primary" onClick={() => run("grammar")} disabled={!!busy || words < 20}>{g ? t.recheck : t.grammarCheck}</Button>
        <Button onClick={() => run("rubric")} disabled={!!busy || words < 20}>{t.rubricCheck}</Button>
      </div>
      {words < 20 && <Muted>{t.needWords}</Muted>}
      {busy && <p role="status" className="text-ink-muted">{t.checking}</p>}
      {err && <p role="alert" className="text-red-pen">{err}</p>}

      {g && (
        <section aria-labelledby="g-title">
          <H2 id="g-title">{t.grammarTitle}</H2>
          {g.summary_vi && <p className="mb-2">{g.summary_vi}</p>}
          {g.issues.length === 0 ? <Muted>{t.noIssues}</Muted> : (
            <>
              <Muted className="mb-2">{d.revealed ? t.savedToBank : t.grammarFix}</Muted>
              {g.text.split(/\n+/).filter((p) => p.trim()).map((p, k) => (
                <AnnotatedSentence key={k} text={p} marks={issueMarks(p, g.issues, d.revealed)} animate={false} />
              ))}
              <ol className="mt-4 list-decimal space-y-3 pl-6">
                {g.issues.map((i, k) => (
                  <li key={k}>
                    <p className={`text-s font-semibold ${i.certainty === "error" ? "text-red-pen" : "text-pencil"}`}>
                      {vi.errors.certainty[i.certainty]}: <span className="font-en font-normal italic">{i.span}</span>
                      {d.revealed && i.correction && <> → <span className="font-en font-normal italic">{i.correction}</span></>}
                    </p>
                    <p>{i.explanation_vi}</p>
                  </li>
                ))}
              </ol>
              {!d.revealed && (
                <div className="mt-4">
                  <Button onClick={reveal} disabled={!revised}>{t.reveal}</Button>
                  {!revised && <p className="text-s text-ink-muted">{t.revealNeedsRevision}</p>}
                </div>
              )}
            </>
          )}
          {!!g.used_well?.length && (
            <p className="mt-4 text-green-pen">{t.usedWell}: <span className="font-en">{g.used_well.map((u) => u.span).join("; ")}</span></p>
          )}
          <div className="mt-4">
            <RuledInput value={d.text} onChange={(v) => update({ text: v })} label={t.textLabel} rows={d.mode === "paragraph" ? 8 : 14} countWords />
          </div>
        </section>
      )}

      {r && (
        <section aria-labelledby="r-title">
          <H2 id="r-title">{t.rubricTitle}</H2>
          <Muted className="mb-4">{t.rubricNote}</Muted>
          {r.criteria.map((c) => (
            <div key={c.id} className="border-t border-rule py-4">
              <H3>{c.name}</H3>
              <p className="text-s text-ink-muted">{t.strengths}</p>
              <p>{c.strengths_vi}</p>
              <p className="mt-2 text-s text-ink-muted">{t.improve}</p>
              <ul className="list-disc pl-6">{c.improve_vi.map((x) => <li key={x}>{x}</li>)}</ul>
              <p className="mt-2 text-s text-ink-muted">{t.evidence}</p>
              {c.evidence.map((q) => <p key={q} className="border-l-2 border-margin pl-3 font-en">{q}</p>)}
            </div>
          ))}
          <p className="border-t border-rule pt-4"><span className="font-semibold">{t.priority}:</span> {r.priority_vi}</p>
        </section>
      )}
      {(g || r) && <p className="text-s text-ink-muted">{t.aiNote}</p>}
    </div>
  );
}
