"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { H1, H2, Loading, Muted } from "@/components/ui";
import { type AiUsage, api } from "@/lib/api";
import { vi } from "@/messages/vi";

type Home = {
  onboarded: boolean;
  daily_minutes: number;
  review_due: number;
  catch_up: boolean;
  recurring_due: number;
  next_lesson: { id: string; title: string; can_shorten: boolean } | null;
  top_errors: { tag: string; label: string; last_30d: number; prev_30d: number }[];
  ai: AiUsage;
};

const primary = "inline-flex min-h-11 items-center rounded-btn bg-ink px-4 font-semibold text-paper hover:bg-ink/90";
const quiet = "inline-flex min-h-11 items-center rounded-btn border border-rule px-4 hover:border-ink-muted";

export default function HomePage() {
  const qc = useQueryClient();
  const { data, error } = useQuery({ queryKey: ["home"], queryFn: () => api<Home>("/home") });
  if (!data) return <Loading error={error} />;

  const setMinutes = async (m: number) => {
    await api("/settings", { method: "PUT", json: { daily_minutes: m } });
    qc.invalidateQueries({ queryKey: ["home"] });
  };
  // One primary action: review first when anything is due (22.3), otherwise the next lesson.
  const reviewFirst = data.review_due > 0;

  return (
    <div className="max-w-3xl">
      <H1>{vi.home.title}</H1>

      {!data.onboarded && (
        <p className="mb-6 border-l-2 border-margin pl-4">
          {vi.home.onboard}{" "}
          <Link href="/onboarding" className="underline underline-offset-4">{vi.home.startOnboarding}</Link>
        </p>
      )}
      {!data.ai.configured && <Muted className="mb-4">{vi.home.aiOff}</Muted>}

      <fieldset className="mb-8 flex flex-wrap items-center gap-x-4 gap-y-1">
        <legend className="sr-only">{vi.home.focus}</legend>
        <span className="text-ink-muted">{vi.home.focus}</span>
        {[15, 30, 60].map((m) => (
          <button key={m} type="button" onClick={() => setMinutes(m)} aria-pressed={data.daily_minutes === m}
            className={`min-h-11 underline-offset-[6px] ${data.daily_minutes === m ? "underline decoration-2" : "text-ink-muted hover:text-ink"}`}>
            {vi.home.minutes(m)}
          </button>
        ))}
      </fieldset>

      <ul className="divide-y divide-rule border-y border-rule">
        <li className="flex flex-wrap items-center justify-between gap-4 py-5">
          <div>
            {data.catch_up && <p className="mb-2">{vi.home.catchUp}</p>}
            <p className="text-l">{vi.home.reviewDue(data.review_due)}</p>
            {data.recurring_due > 0 && <Muted>{vi.home.recurringDue(data.recurring_due)}</Muted>}
          </div>
          {reviewFirst && <Link href="/review" className={primary}>{vi.home.startReview}</Link>}
        </li>
        <li className="flex flex-wrap items-center justify-between gap-4 py-5">
          {data.next_lesson ? (
            <>
              <div>
                <p className="text-ink-muted">{vi.home.nextLesson}</p>
                <p className="text-l">{data.next_lesson.title}</p>
                {data.next_lesson.can_shorten && <Muted>{vi.home.canShorten}</Muted>}
              </div>
              <Link href={`/grammar/${data.next_lesson.id}`} className={reviewFirst ? quiet : primary}>
                {vi.home.openLesson}
              </Link>
            </>
          ) : (
            <Muted>{vi.home.allLessonsStarted}</Muted>
          )}
        </li>
      </ul>

      <H2>{vi.home.topErrors}</H2>
      {data.top_errors.length === 0 ? (
        <Muted>{vi.home.noErrors}</Muted>
      ) : (
        <table className="w-full max-w-xl text-left">
          <thead className="text-ink-muted">
            <tr className="border-b border-rule">
              <th className="py-2 font-normal">{vi.home.tag}</th>
              <th className="py-2 font-normal text-right">{vi.home.last30}</th>
              <th className="py-2 font-normal text-right">{vi.home.prev30}</th>
            </tr>
          </thead>
          <tbody>
            {data.top_errors.map((e) => (
              <tr key={e.tag} className="border-b border-rule">
                <td className="py-2">
                  <Link href={`/errors?tag=${e.tag}`} className="underline decoration-rule underline-offset-4">{e.label}</Link>
                </td>
                <td className="py-2 text-right tabular-nums">{e.last_30d}</td>
                <td className="py-2 text-right tabular-nums text-ink-muted">{e.prev_30d}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
