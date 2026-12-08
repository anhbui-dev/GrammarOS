"use client";

import { useQuery } from "@tanstack/react-query";
import { Benchmarks } from "@/components/Benchmarks";
import { H1, H2, Loading, MasteryMeter, Muted } from "@/components/ui";
import { type ProgressPoint, api } from "@/lib/api";
import { vi } from "@/messages/vi";

type P = {
  points: ProgressPoint[];
  metrics: Record<string, number | null>;
  weekly_unlabeled: { week_start: string; accuracy: number | null; n: number }[];
  streak_days: number;
  topics: { covered: number; total: number };
};

export default function ProgressPage() {
  const { data, error } = useQuery({ queryKey: ["progress"], queryFn: () => api<P>("/progress") });
  if (!data) return <Loading error={error} />;
  const unit = (k: string) => (k === "median_production_latency_s" ? " giây" : k === "attempts" ? "" : "%");
  return (
    <div className="max-w-5xl">
      <H1>{vi.progress.title}</H1>
      <Muted className="max-w-[68ch]">{vi.progress.note}</Muted>
      <p className="mt-4 font-semibold">{vi.progress.streak(data.streak_days)}</p>
      <p>{vi.progress.topics(data.topics.covered, data.topics.total)}</p>
      <Benchmarks />

      <ul className="mt-6 divide-y divide-rule border-y border-rule">
        {data.points.map((p) => (
          <li key={p.id} className="grid grid-cols-1 gap-3 py-4 md:grid-cols-[minmax(0,14rem)_10rem_minmax(0,1fr)]">
            <span className="text-l">{p.title}</span>
            <span>
              {vi.grammar.state[p.state]}
              <span className="block text-s text-ink-muted">
                {p.score == null ? vi.common.noData : `${p.score}, ${vi.progress.confidence[p.confidence ?? "low"]}`}
              </span>
            </span>
            <MasteryMeter components={p.components} />
          </li>
        ))}
      </ul>

      <H2>{vi.progress.metrics}</H2>
      <dl className="max-w-xl divide-y divide-rule border-y border-rule">
        {Object.entries(vi.progress.m).map(([k, label]) => (
          <div key={k} className="flex justify-between gap-4 py-2">
            <dt>{label}</dt>
            <dd className="tabular-nums">{data.metrics[k] == null ? <span className="text-ink-muted">{vi.common.noData}</span> : `${data.metrics[k]}${unit(k)}`}</dd>
          </div>
        ))}
      </dl>

      <H2>{vi.progress.weekly}</H2>
      <WeeklyChart weeks={data.weekly_unlabeled} />
    </div>
  );
}

function WeeklyChart({ weeks }: { weeks: P["weekly_unlabeled"] }) {
  const pts = weeks.map((w, i) => ({ ...w, i })).filter((w) => w.accuracy != null);
  if (pts.length === 0) return <Muted>{vi.progress.weeklyEmpty}</Muted>;
  const W = 560, H = 160, x = (i: number) => 24 + (i * (W - 72)) / 7, y = (v: number) => H - 24 - (v * (H - 48)) / 100;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full max-w-xl" role="img"
      aria-label={pts.map((p) => `Tuần ${p.week_start}: ${p.accuracy}%`).join(", ")}>
      <line x1="24" x2={W - 48} y1={H - 24} y2={H - 24} stroke="var(--rule)" />
      <polyline fill="none" stroke="var(--ink)" strokeWidth="1.5" points={pts.map((p) => `${x(p.i)},${y(p.accuracy!)}`).join(" ")} />
      {pts.map((p) => (
        <g key={p.i}>
          <circle cx={x(p.i)} cy={y(p.accuracy!)} r="3" fill="var(--ink)" />
          <text x={x(p.i)} y={y(p.accuracy!) - 8} textAnchor="middle" fontSize="12" fill="var(--ink)">{p.accuracy}%</text>
          <text x={x(p.i)} y={H - 6} textAnchor="middle" fontSize="11" fill="var(--ink-muted)">{p.week_start.slice(5)}</text>
        </g>
      ))}
    </svg>
  );
}
