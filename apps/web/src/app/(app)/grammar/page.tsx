"use client";

import { useQuery } from "@tanstack/react-query";
import { Check, Lock } from "lucide-react";
import Link from "next/link";
import { Sticker } from "@/components/Sticker";
import { H1, H2, Loading, Muted } from "@/components/ui";
import { type Roadmap, type StageTestStatus, api } from "@/lib/api";
import { vi } from "@/messages/vi";

const t = vi.grammar.roadmap;
const LEVEL_COLOR: Record<string, string> = {
  not_started: "text-ink-muted", diagnosed: "text-ink-muted", learning: "text-ink", practicing: "text-ink",
  provisional_mastered: "text-green-pen", mastered: "text-green-pen", lapsed: "text-red-pen",
};

function StageTest({ id, test }: { id: string; test: StageTestStatus }) {
  const s = vi.grammar.stageTest;
  return (
    <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 rounded-pop border-2 border-dashed border-rule px-4 py-3">
      <Sticker name="medal" className={`size-16 ${test.passed ? "" : "opacity-35 grayscale"}`} />
      <span className="min-w-0 flex-1">
        <span className="block text-l font-semibold">{s.name}</span>
        <span className={`block text-s ${test.passed ? "text-green-pen" : "text-ink-muted"}`}>
          {test.best ? s.best(test.best.score, test.best.total, test.passed) : test.unlocked ? s.ready : s.locked}
        </span>
      </span>
      {test.unlocked && (
        <Link href={`/grammar/stage/${id}`} className="min-h-11 content-center rounded-btn border border-rule bg-surface px-4 hover:border-ink-muted">
          {test.best ? s.again : s.start}
        </Link>
      )}
      {!test.unlocked && <Lock aria-hidden="true" className="size-5 text-ink-muted" />}
    </div>
  );
}

export default function GrammarList() {
  const { data, error } = useQuery({ queryKey: ["roadmap"], queryFn: () => api<Roadmap>("/grammar/roadmap") });
  if (!data) return <Loading error={error} />;
  const items = data.stages.flatMap((s) => s.items);
  const ready = items.filter((i) => i.available).length;
  const started = items.filter((i) => i.available && i.state !== "not_started").length;
  // where to continue: the first lesson on the path that is not finished
  const current = items.find((i) => i.available && i.parts_done < 4)?.id;
  return (
    <div className="max-w-3xl">
      <div className="flex items-start justify-between gap-4">
        <div>
          <H1>{vi.grammar.title}</H1>
          <Muted className="max-w-[60ch]">{t.intro}</Muted>
          <p className="mt-2 mb-6 text-s text-ink-muted">{t.summary(items.length, ready, started)}</p>
        </div>
        <Sticker name="read" className="size-24 md:size-32" />
      </div>
      {data.stages.map((st) => (
        <section key={st.id} aria-labelledby={`stage-${st.id}`}>
          <H2 id={`stage-${st.id}`}>{st.title_vi}</H2>
          <p className="mb-3 max-w-[68ch] text-ink-muted">{st.goal_vi}</p>
          <ol className="divide-y divide-rule border-y border-rule">
            {st.items.map((g, n) => {
              const done = g.parts_done >= 4;
              const now = g.id === current;
              const body = (
                <>
                  <span aria-hidden="true" className={`grid size-9 shrink-0 place-items-center rounded-pop border-2 text-s font-semibold ${done ? "border-ink bg-ink text-paper" : now ? "border-brand text-brand" : "border-rule text-ink-muted"}`}>
                    {done ? <Check className="size-4" /> : n + 1}
                  </span>
                  {/* title and status sit side by side only when there is room */}
                  <span className="flex min-w-0 flex-1 flex-col gap-x-6 gap-y-1 sm:flex-row sm:items-center">
                  <span className="min-w-0 flex-1">
                    <span className={`block text-l ${g.available ? "" : "text-ink-muted"}`}>{g.title}</span>
                    <span className="block text-s text-ink-muted">{g.why_vi}</span>
                    {g.available && g.state !== "not_started" && <span className="mt-1 block text-s">{t.next[g.state]}</span>}
                  </span>
                  {g.available ? (
                    <span className="shrink-0 text-s sm:text-right">
                      <span className={`block ${g.parts_done >= 4 ? "font-semibold text-green-pen" : "text-ink-muted"}`}>
                        {t.parts(g.parts_done)}
                      </span>
                      <span className="block text-ink-muted">
                        {t.level}: <span className={`font-semibold ${LEVEL_COLOR[g.state] ?? ""}`}>{vi.grammar.state[g.state]}</span>
                      </span>
                      <span className="block text-ink-muted">{g.cefr_level}</span>
                    </span>
                  ) : <span className="shrink-0 text-s text-pencil">{t.planned}</span>}
                  </span>
                </>
              );
              const cls = `flex items-center gap-x-4 gap-y-1 px-2 py-4 ${now ? "bg-leaf/40" : ""}`;
              return (
                <li key={g.id}>
                  {g.available
                    ? <Link href={`/grammar/${g.id}`} aria-current={now ? "step" : undefined} className={`${cls} hover:bg-surface`}>{body}</Link>
                    : <div className={cls}>{body}</div>}
                </li>
              );
            })}
          </ol>
          <StageTest id={st.id} test={st.test} />
        </section>
      ))}
    </div>
  );
}
