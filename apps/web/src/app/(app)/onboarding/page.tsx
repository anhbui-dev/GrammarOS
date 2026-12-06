"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { ExerciseRunner } from "@/components/ExerciseRunner";
import { Button, H1, Loading, Muted, RuledInput } from "@/components/ui";
import { type Exercise, type Result, api } from "@/lib/api";
import { vi } from "@/messages/vi";

const field = "min-h-11 rounded-input border border-rule bg-paper-sunken px-3";

export default function Onboarding() {
  const [step, setStep] = useState(0);
  const [goal, setGoal] = useState({ exam_type: "academic", target_band: 7, daily_minutes: 30, exam_date: "" });
  const [aiEnabled, setAi] = useState(true);
  const [essay, setEssay] = useState("");
  const placement = useQuery({ queryKey: ["placement"], queryFn: () => api<{ items: Exercise[] }>("/onboarding/placement") });
  const [pi, setPi] = useState(0);
  const [results, setResults] = useState<Result[]>([]);

  const finish = async () => {
    await api("/onboarding", {
      method: "POST",
      json: { ...goal, exam_date: goal.exam_date || undefined, ai_enabled: aiEnabled,
        baseline_prompt: vi.onboarding.baselinePrompt, baseline_text: essay },
    });
    location.href = "/";
  };

  return (
    <div className="max-w-5xl">
      <ol className="mb-6 flex flex-wrap gap-x-6 text-ink-muted">
        {vi.onboarding.steps.map((s, i) => (
          <li key={s} aria-current={step === i ? "step" : undefined} className={step === i ? "text-ink underline decoration-2 underline-offset-[6px]" : ""}>
            {i + 1}. {s}
          </li>
        ))}
      </ol>
      <H1>{vi.onboarding.steps[step]}</H1>

      {step === 0 && (
        <div className="grid max-w-md gap-4">
          <Muted>{vi.onboarding.goalIntro}</Muted>
          <label className="grid gap-1">{vi.settings.examType}
            <select className={field} value={goal.exam_type} onChange={(e) => setGoal({ ...goal, exam_type: e.target.value })}>
              <option value="academic">{vi.settings.academic}</option>
              <option value="general">{vi.settings.general}</option>
            </select>
          </label>
          <label className="grid gap-1">{vi.settings.targetBand}
            <input type="number" min={4} max={9} step={0.5} className={field} value={goal.target_band}
              onChange={(e) => setGoal({ ...goal, target_band: Number(e.target.value) })} />
          </label>
          <label className="grid gap-1">{vi.settings.examDate}
            <input type="date" className={field} value={goal.exam_date} onChange={(e) => setGoal({ ...goal, exam_date: e.target.value })} />
          </label>
          <label className="grid gap-1">{vi.settings.dailyMinutes}
            <select className={field} value={goal.daily_minutes} onChange={(e) => setGoal({ ...goal, daily_minutes: Number(e.target.value) })}>
              {[15, 30, 60].map((m) => <option key={m} value={m}>{vi.home.minutes(m)}</option>)}
            </select>
          </label>
          <Button variant="primary" className="justify-self-start" onClick={() => setStep(1)}>{vi.common.continue}</Button>
        </div>
      )}

      {step === 1 && (
        <div className="max-w-[68ch] space-y-4">
          <p className="text-l">{vi.settings.aiPrivacy}</p>
          <label className="flex min-h-11 items-center gap-3">
            <input type="checkbox" checked={aiEnabled} onChange={(e) => setAi(e.target.checked)} className="size-4 accent-[var(--ink)]" />
            {vi.settings.aiEnabled}
          </label>
          <Button variant="primary" onClick={() => setStep(2)}>{vi.common.continue}</Button>
        </div>
      )}

      {step === 2 && (!placement.data ? <Loading error={placement.error} /> : (() => {
        const items = placement.data.items;
        if (!items.length || pi >= items.length) {
          const ok = results.filter((r) => r === "correct" || r === "correct_alt").length;
          return (
            <div className="space-y-4">
              <p className="text-l">{items.length ? vi.onboarding.placementDone(ok, results.length) : vi.onboarding.placementEmpty}</p>
              <Button variant="primary" onClick={() => setStep(3)}>{vi.common.continue}</Button>
            </div>
          );
        }
        return (
          <>
            <Muted className="mb-1 max-w-[68ch]">{vi.onboarding.placementIntro}</Muted>
            <p className="mb-4 text-s text-ink-muted">{vi.review.progress(pi + 1, items.length)}</p>
            <ExerciseRunner key={items[pi].id} exercise={items[pi]} context="placement"
              onDone={(d) => { setResults((r) => [...r, d.result]); setPi((n) => n + 1); }} />
          </>
        );
      })())}

      {step === 3 && (
        <div className="max-w-[68ch] space-y-4">
          <Muted>{vi.onboarding.baselineIntro}</Muted>
          <p className="font-en text-l">{vi.onboarding.baselinePrompt}</p>
          <RuledInput value={essay} onChange={setEssay} label={vi.ex.writeHere} rows={14} countWords />
          <div className="flex gap-6">
            <Button variant="primary" onClick={finish} disabled={!essay.trim()}>{vi.onboarding.finish}</Button>
            <Button variant="text" onClick={finish}>{vi.onboarding.later}</Button>
          </div>
        </div>
      )}
    </div>
  );
}
