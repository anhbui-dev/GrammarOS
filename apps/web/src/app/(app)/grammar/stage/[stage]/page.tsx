"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { ExerciseRunner } from "@/components/ExerciseRunner";
import { Button, H1, H2, Loading, Muted, StatusLabel } from "@/components/ui";
import { Sticker } from "@/components/Sticker";
import { type Exercise, api } from "@/lib/api";
import { vi } from "@/messages/vi";

const t = vi.grammar.stageTest;

type Test = { test_id: string; stage: { id: string; title_vi: string }; earlier: number; items: Exercise[] };
type Score = {
  score: number;
  total: number;
  passed: boolean;
  detail: { grammar_point_id: string | null; title: string; correct: number; total: number }[];
};

export default function StageTestPage() {
  const { stage } = useParams<{ stage: string }>();
  const qc = useQueryClient();
  const [round, setRound] = useState(0);
  // each round starts a new test with fresh questions (POST), so it is never refetched or cached
  const { data: test, error } = useQuery({
    queryKey: ["stageTest", stage, round],
    queryFn: () => api<Test>(`/grammar/stages/${stage}/test`, { method: "POST" }),
    staleTime: Infinity, gcTime: 0, retry: false, refetchOnWindowFocus: false,
  });
  const [i, setI] = useState(-1); // -1: intro screen
  const [score, setScore] = useState<Score | null>(null);
  const start = () => { setScore(null); setI(-1); setRound((n) => n + 1); };

  const next = async () => {
    if (!test) return;
    if (i + 1 < test.items.length) return setI(i + 1);
    setScore(await api<Score>(`/grammar/stage-tests/${test.test_id}/finish`, { method: "POST" }));
    qc.invalidateQueries({ queryKey: ["roadmap"] });
  };

  if (error) return <Muted>{error instanceof Error ? error.message : vi.common.loadFailed}</Muted>;
  if (!test) return <Loading />;
  return (
    <div className="max-w-6xl">
      <H1>{t.name}</H1>
      <p className="mb-4 text-ink-muted">{test.stage.title_vi}</p>
      {score ? (
        <div className="max-w-[68ch] space-y-4" role="status">
          <Sticker name={score.passed ? "party" : "think"} className="pop-in size-36" />
          <p className="text-l font-semibold">{t.result(score.score, score.total)}</p>
          <StatusLabel kind={score.passed ? "ok" : "bad"}>{score.passed ? t.passed : t.failed}</StatusLabel>
          <H2>{t.byLesson}</H2>
          <ul className="divide-y divide-rule border-y border-rule">
            {score.detail.map((d) => (
              <li key={d.grammar_point_id ?? "x"} className="flex items-baseline justify-between gap-6 py-3">
                {d.grammar_point_id
                  ? <Link href={`/grammar/${d.grammar_point_id}`} className="min-w-0 underline decoration-rule underline-offset-4 hover:decoration-ink">{d.title}</Link>
                  : <span>{d.title}</span>}
                <span className={`shrink-0 font-semibold ${d.correct === d.total ? "text-green-pen" : d.correct / d.total < 0.5 ? "text-red-pen" : ""}`}>
                  {t.lessonScore(d.correct, d.total)}
                </span>
              </li>
            ))}
          </ul>
          <div className="flex flex-wrap gap-3">
            <Button variant="primary" onClick={start}>{t.again}</Button>
            <Link href="/grammar" className="min-h-11 content-center underline underline-offset-4">{t.back}</Link>
          </div>
        </div>
      ) : i < 0 ? (
        <div className="max-w-[68ch] space-y-4">
          <Muted>{t.intro(test.earlier)}</Muted>
          <Button variant="primary" onClick={() => setI(0)}>{t.start}</Button>
        </div>
      ) : (
        <>
          <p className="mb-4 text-ink-muted">{vi.review.progress(i + 1, test.items.length)}</p>
          <ExerciseRunner key={test.items[i].id + i} exercise={test.items[i]} context="stage_test" onDone={next} />
        </>
      )}
    </div>
  );
}
