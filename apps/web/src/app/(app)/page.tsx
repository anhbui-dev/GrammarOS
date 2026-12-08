"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, BookOpen, Check, ChevronRight, Flame, PenLine } from "lucide-react";
import Link from "next/link";
import { Sticker } from "@/components/Sticker";
import { H2, Loading, Muted } from "@/components/ui";
import { type AiUsage, api } from "@/lib/api";
import { vi } from "@/messages/vi";

type Reward = keyof typeof vi.home.stickers;
type Home = {
  onboarded: boolean;
  daily_minutes: number;
  review_due: number;
  catch_up: boolean;
  recurring_due: number;
  next_lesson: { id: string; title: string; can_shorten: boolean } | null;
  top_errors: { tag: string; label: string; last_30d: number; prev_30d: number }[];
  ai: AiUsage;
  streak_days: number;
  week: boolean[];
  today_index: number;
  days_to_exam: number | null;
  stickers: Reward[];
};

const primary = "inline-flex min-h-12 items-center gap-2 rounded-btn bg-brand px-6 font-semibold text-on-brand hover:bg-brand/90";
const row = "flex items-center gap-4 border-b border-rule py-4 hover:bg-surface";
const tile = "grid size-11 shrink-0 place-items-center rounded-btn border border-ink bg-surface";
const panel = "rounded-pop border border-rule bg-surface p-5";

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
  const mood = data.catch_up ? "love" : data.streak_days === 0 && data.stickers.length > 0 ? "sleep" : reviewFirst ? "wave" : "relax";
  const max = Math.max(1, ...data.top_errors.map((e) => e.last_30d));

  return (
    <div className="grid max-w-6xl gap-x-12 gap-y-10 xl:grid-cols-[minmax(0,1fr)_20rem]">
      <div className="min-w-0">
        <p className="text-ink-muted">
          {vi.home.title}{data.days_to_exam != null && data.days_to_exam >= 0 && `, ${vi.home.examIn(data.days_to_exam)}`}
        </p>
        <div className="flex items-center justify-between gap-4 border-b border-rule pb-7">
          <div className="min-w-0">
            <h1 className="mt-2 mb-5 text-h1 font-semibold">
              {reviewFirst ? <>{data.review_due} {vi.home.itemsA} <span className="marker">{vi.home.itemsB}</span></> : vi.home.reviewDue(0)}
            </h1>
            {data.catch_up && <p className="mb-4 max-w-[48ch]">{vi.home.catchUp}</p>}
            {reviewFirst && (
              <Link href="/review" className={primary}>{vi.home.startReview}<ArrowRight aria-hidden="true" className="size-5" /></Link>
            )}
            {data.recurring_due > 0 && <Muted className="mt-3">{vi.home.recurringDue(data.recurring_due)}</Muted>}
          </div>
          <Sticker name={mood} className="size-28 md:size-44" />
        </div>

        {!data.onboarded && (
          <p className="mt-5 border-l-2 border-margin pl-4">
            {vi.home.onboard}{" "}
            <Link href="/onboarding" className="underline underline-offset-4">{vi.home.startOnboarding}</Link>
          </p>
        )}
        {!data.ai.configured && <Muted className="mt-4">{vi.home.aiOff}</Muted>}

        <H2>{vi.home.keepGoing}</H2>
        {data.next_lesson ? (
          <Link href={`/grammar/${data.next_lesson.id}`} className={row}>
            <span className={tile}><BookOpen aria-hidden="true" className="size-5" /></span>
            <span className="min-w-0 flex-1">
              <span className="block text-s text-ink-muted">{vi.home.nextLesson}</span>
              <span className="block font-semibold">{data.next_lesson.title}</span>
              {data.next_lesson.can_shorten && <span className="block text-s text-ink-muted">{vi.home.canShorten}</span>}
            </span>
            <ChevronRight aria-hidden="true" className="size-5 shrink-0" />
          </Link>
        ) : (
          <Muted>{vi.home.allLessonsStarted}</Muted>
        )}
        <Link href="/writing" className={row}>
          <span className={tile}><PenLine aria-hidden="true" className="size-5" /></span>
          <span className="min-w-0 flex-1 font-semibold">{vi.home.write}</span>
          <ChevronRight aria-hidden="true" className="size-5 shrink-0" />
        </Link>

        <fieldset className="mt-4 flex flex-wrap items-center gap-2">
          <legend className="sr-only">{vi.home.focus}</legend>
          <span className="text-ink-muted">{vi.home.focus}</span>
          {[15, 30, 60].map((m) => (
            <button key={m} type="button" onClick={() => setMinutes(m)} aria-pressed={data.daily_minutes === m}
              className={`min-h-11 rounded-btn px-3 ${data.daily_minutes === m ? "bg-leaf font-semibold" : "text-ink-muted hover:text-ink"}`}>
              {vi.home.minutes(m)}
            </button>
          ))}
        </fieldset>

        <H2>{vi.home.topErrors}</H2>
        {data.top_errors.length === 0 ? (
          <Muted>{vi.home.noErrors}</Muted>
        ) : (
          <table className="w-full text-left">
            <thead className="text-ink-muted">
              <tr className="border-b border-rule">
                <th className="py-2 font-normal">{vi.home.tag}</th>
                <th className="py-2 text-right font-normal">{vi.home.last30}</th>
                <th className="py-2 pl-3 text-right font-normal">{vi.home.prev30}</th>
              </tr>
            </thead>
            <tbody>
              {data.top_errors.map((e) => (
                <tr key={e.tag} className="border-b border-rule">
                  <td className="py-2 pr-2">
                    <Link href={`/errors?tag=${e.tag}`} className="underline decoration-rule underline-offset-4">{e.label}</Link>
                  </td>
                  <td className="py-2 text-right tabular-nums whitespace-nowrap">
                    <span aria-hidden="true" className="mr-2 hidden h-2 rounded-pop bg-brand align-middle sm:inline-block"
                      style={{ width: `${(48 * e.last_30d) / max}px` }} />
                    {e.last_30d}
                  </td>
                  <td className="py-2 pl-3 text-right tabular-nums text-ink-muted">{e.prev_30d}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <aside className="grid content-start gap-4 md:grid-cols-2 xl:grid-cols-1">
        <section className={panel} aria-label={vi.home.week}>
          <div className="flex items-center justify-between">
            <h2 className="text-h3 font-semibold">{vi.home.week}</h2>
            <span className="flex items-center gap-1 font-display text-h3 font-semibold">
              <Flame aria-hidden="true" className="size-5 text-red-pen" fill="currentColor" />
              <span aria-hidden="true">{data.streak_days}</span>
              <span className="sr-only">{vi.progress.streak(data.streak_days)}</span>
            </span>
          </div>
          <ol className="mt-3 grid grid-cols-7 gap-1 text-center text-s text-ink-muted">
            {data.week.map((done, i) => (
              <li key={i}>
                <span className={`mb-1 grid aspect-square place-items-center rounded-input border ${done ? "border-ink bg-ink text-paper" : i === data.today_index ? "border-2 border-brand" : "border-rule"}`}>
                  {done && <Check aria-hidden="true" className="size-4" />}
                </span>
                {vi.home.days[i]}
                <span className="sr-only">{done ? vi.home.studied : vi.home.notStudied}</span>
              </li>
            ))}
          </ol>
        </section>

        <section className={panel} aria-label={vi.home.album}>
          <div className="flex items-center justify-between">
            <h2 className="text-h3 font-semibold">{vi.home.album}</h2>
            <span className="text-s text-ink-muted">{data.stickers.length}/{Object.keys(vi.home.stickers).length}</span>
          </div>
          <ul className="mt-3 grid grid-cols-4 gap-x-1 gap-y-3 text-center text-s">
            {(Object.keys(vi.home.stickers) as Reward[]).map((name) => {
              const has = data.stickers.includes(name);
              return (
                <li key={name} className={has ? "" : "text-ink-muted"}>
                  <Sticker name={name} className={`mx-auto size-14 ${has ? "" : "opacity-30 grayscale"}`} />
                  <span className="block leading-tight">{vi.home.stickers[name]}</span>
                  {!has && <span className="sr-only">{vi.home.locked}</span>}
                </li>
              );
            })}
          </ul>
        </section>
      </aside>
    </div>
  );
}
