"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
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
    <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-2 border-b border-rule py-4">
      <span className="min-w-0">
        <span className="block text-l font-semibold">{s.name}</span>
        <span className={`block text-s ${test.passed ? "text-green-pen" : "text-ink-muted"}`}>
          {test.best ? s.best(test.best.score, test.best.total, test.passed) : test.unlocked ? s.ready : s.locked}
        </span>
      </span>
      {test.unlocked && (
        <Link href={`/grammar/stage/${id}`} className="min-h-11 content-center rounded-btn border border-rule px-4 hover:border-ink-muted">
          {test.best ? s.again : s.start}
        </Link>
      )}
    </div>
  );
}

export default function GrammarList() {
  const { data, error } = useQuery({ queryKey: ["roadmap"], queryFn: () => api<Roadmap>("/grammar/roadmap") });
  if (!data) return <Loading error={error} />;
  const items = data.stages.flatMap((s) => s.items);
  const ready = items.filter((i) => i.available).length;
  const started = items.filter((i) => i.available && i.state !== "not_started").length;
  return (
    <div className="max-w-3xl">
      <H1>{vi.grammar.title}</H1>
      <Muted className="max-w-[68ch]">{t.intro}</Muted>
      <p className="mt-2 mb-6 text-s text-ink-muted">{t.summary(items.length, ready, started)}</p>
      {data.stages.map((st) => (
        <section key={st.id} aria-labelledby={`stage-${st.id}`}>
          <H2 id={`stage-${st.id}`}>{st.title_vi}</H2>
          <p className="mb-3 max-w-[68ch] text-ink-muted">{st.goal_vi}</p>
          <ol className="divide-y divide-rule border-y border-rule">
            {st.items.map((g) => {
              const body = (
                <>
                  <span className="min-w-0">
                    <span className={`block text-l ${g.available ? "" : "text-ink-muted"}`}>{g.title}</span>
                    <span className="block text-s text-ink-muted">{g.why_vi}</span>
                    {g.available && g.state !== "not_started" && <span className="mt-1 block text-s">{t.next[g.state]}</span>}
                  </span>
                  {g.available ? (
                    <span className="shrink-0 text-right text-s">
                      <span className={`block ${g.parts_done >= 4 ? "font-semibold text-green-pen" : "text-ink-muted"}`}>
                        {g.parts_done >= 4 && <span aria-hidden="true">✓ </span>}{t.parts(g.parts_done)}
                      </span>
                      <span className="block text-ink-muted">
                        {t.level}: <span className={`font-semibold ${LEVEL_COLOR[g.state] ?? ""}`}>{vi.grammar.state[g.state]}</span>
                      </span>
                      <span className="block text-ink-muted">{g.cefr_level}</span>
                    </span>
                  ) : <span className="shrink-0 text-s text-pencil">{t.planned}</span>}
                </>
              );
              const cls = "flex items-baseline justify-between gap-x-6 gap-y-1 py-4";
              return (
                <li key={g.id}>
                  {g.available
                    ? <Link href={`/grammar/${g.id}`} className={`${cls} hover:bg-paper-sunken`}>{body}</Link>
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
