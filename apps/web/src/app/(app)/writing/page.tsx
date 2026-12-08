"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button, H1, H2, Loading, Muted } from "@/components/ui";
import { Sticker } from "@/components/Sticker";
import { type Draft, api } from "@/lib/api";
import { vi } from "@/messages/vi";

const t = vi.writing;

type Prompt = { id: string; task: "task1" | "task2"; kind: string; text: string; min_words: number };
type DraftRow = { id: string; mode: string; task: string; prompt_text: string; words: number; checked_at: string | null };
type Trends = {
  items: { id: string; prompt_text: string; checked_at: string; words: number; errors: number; per_100_words: number | null;
    top_tags: { tag: string; label: string; n: number }[] }[];
  recurring: { tag: string; label: string; drafts: number }[];
};

export default function WritingPage() {
  const router = useRouter();
  const prompts = useQuery({ queryKey: ["prompts"], queryFn: () => api<{ items: Prompt[] }>("/writing/prompts") });
  const drafts = useQuery({ queryKey: ["drafts"], queryFn: () => api<{ items: DraftRow[] }>("/writing/drafts") });
  const trends = useQuery({ queryKey: ["trends"], queryFn: () => api<Trends>("/writing/trends") });
  const [busy, setBusy] = useState("");

  const start = async (id: string) => {
    setBusy(id);
    const d = await api<Draft>("/writing/drafts", { method: "POST", json: { prompt_id: id, mode: "essay" } });
    router.push(`/writing/${d.id}`);
  };

  return (
    <div className="max-w-6xl">
      <div className="flex max-w-3xl items-start justify-between gap-4">
        <div>
          <H1>{t.title}</H1>
          <Muted className="mb-6 max-w-[60ch]">{t.intro}</Muted>
        </div>
        <Sticker name="write" className="size-24 md:size-28" />
      </div>
      <p className="mb-6"><Link href="/writing/method" className="underline underline-offset-4">{t.method.open}</Link></p>

      <H2>{t.myDrafts}</H2>
      {!drafts.data ? <Loading error={drafts.error} /> : drafts.data.items.length === 0 ? <Muted>{t.noDrafts}</Muted> : (
        <ul className="max-w-3xl divide-y divide-rule border-y border-rule">
          {drafts.data.items.map((d) => (
            <li key={d.id}>
              <Link href={`/writing/${d.id}`} className="block py-3 hover:bg-paper-sunken">
                <span className="line-clamp-2 font-en">{d.prompt_text}</span>
                <span className="text-s text-ink-muted">
                  {d.mode === "paragraph" ? t.paragraph : t.essay} · {d.task === "task1" ? t.task1 : t.task2} · {t.words(d.words)} · {d.checked_at ? t.checked : t.notChecked}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}

      {!prompts.data ? <Loading error={prompts.error} /> : (["task2", "task1"] as const).map((task) => (
        <section key={task}>
          <H2>{task === "task2" ? t.task2 : t.task1}</H2>
          <ul className="max-w-3xl divide-y divide-rule border-y border-rule">
            {prompts.data.items.filter((p) => p.task === task).map((p) => (
              <li key={p.id} className="flex flex-col gap-2 py-4 sm:flex-row sm:items-start sm:justify-between sm:gap-6">
                <div className="min-w-0">
                  <p className="whitespace-pre-line font-en">{p.text}</p>
                  <p className="text-s text-ink-muted">{t.kinds[p.kind] ?? p.kind} · {t.minWords(p.min_words)}</p>
                </div>
                <Button className="shrink-0" onClick={() => start(p.id)} disabled={!!busy}>{t.start}</Button>
              </li>
            ))}
          </ul>
        </section>
      ))}

      <H2>{t.trends}</H2>
      {!trends.data ? <Loading error={trends.error} /> : trends.data.items.length === 0 ? <Muted className="max-w-[68ch]">{t.noTrends}</Muted> : (
        <>
          <ul className="max-w-3xl divide-y divide-rule border-y border-rule">
            {trends.data.items.map((r) => (
              <li key={r.id} className="grid grid-cols-1 gap-1 py-3 sm:grid-cols-[1fr_auto] sm:gap-6">
                <Link href={`/writing/${r.id}`} className="min-w-0 truncate font-en underline decoration-rule underline-offset-4">{r.prompt_text}</Link>
                <span className="text-s tabular-nums text-ink-muted">
                  {new Date(r.checked_at).toLocaleDateString("vi-VN")} · {t.words(r.words)} · {t.errorsCol}: {r.errors}
                  {r.per_100_words != null && ` · ${t.perHundred}: ${r.per_100_words}`}
                </span>
                {r.top_tags.length > 0 && (
                  <span className="text-s sm:col-span-2">{t.topTags}: {r.top_tags.map((x) => `${x.label} (${x.n})`).join(", ")}</span>
                )}
              </li>
            ))}
          </ul>
          {trends.data.recurring.length > 0 && (
            <>
              <p className="mt-4 font-semibold">{t.recurring}</p>
              <ul>
                {trends.data.recurring.map((x) => (
                  <li key={x.tag}><Link href={`/errors?tag=${x.tag}`} className="underline underline-offset-4">{x.label}</Link> · {t.inDrafts(x.drafts)}</li>
                ))}
              </ul>
            </>
          )}
        </>
      )}
    </div>
  );
}
