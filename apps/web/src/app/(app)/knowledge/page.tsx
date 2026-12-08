"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useState } from "react";
import { ClusterView } from "@/components/ClusterView";
import { Button, H1, H2, Loading, Muted } from "@/components/ui";
import { type Cluster, api } from "@/lib/api";
import { vi } from "@/messages/vi";

const t = vi.knowledge;
const field = "min-h-11 rounded-input border border-rule bg-paper-sunken px-3";

type Overview = {
  topics: { id: string; title: string; title_vi: string; review_status: string; clusters: number }[];
  favorites: { ref_id: string; kind: string; topic_id: string; cluster_id: string; text: string }[];
  quiz_due: number;
};

export default function KnowledgePage() {
  const { data, error } = useQuery({ queryKey: ["knowledge"], queryFn: () => api<Overview>("/knowledge/topics") });
  const [q, setQ] = useState("");
  const [fn, setFn] = useState("");
  const [type, setType] = useState("");
  const [hits, setHits] = useState<Cluster[] | null>(null);

  const search = async (e?: React.FormEvent) => {
    e?.preventDefault();
    const qs = new URLSearchParams({ q, ...(fn && { function: fn }), ...(type && { essay_type: type }) });
    setHits((await api<{ items: Cluster[] }>(`/knowledge/search?${qs}`)).items);
  };

  return (
    <div className="max-w-6xl">
      <H1>{t.title}</H1>
      <Muted className="mb-6 max-w-[68ch]">{t.intro}</Muted>

      <form onSubmit={search} role="search" className="mb-2 flex max-w-3xl flex-wrap gap-3">
        <label className="min-w-0 grow basis-64">
          <span className="sr-only">{t.search}</span>
          <input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={t.search} className={`${field} w-full`} />
        </label>
        <label>
          <span className="sr-only">{t.anyFunction}</span>
          <select value={fn} onChange={(e) => setFn(e.target.value)} className={field}>
            <option value="">{t.anyFunction}</option>
            {Object.entries(t.functions).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </label>
        <label>
          <span className="sr-only">{t.anyEssayType}</span>
          <select value={type} onChange={(e) => setType(e.target.value)} className={field}>
            <option value="">{t.anyEssayType}</option>
            {Object.entries(t.essayTypeNames).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </label>
        <Button variant="primary" type="submit">{t.searchBtn}</Button>
      </form>
      {hits && (
        <section aria-live="polite">
          <Muted className="my-4">{t.results(hits.length)}</Muted>
          {hits.map((c) => <ClusterView key={c.id} c={c} />)}
        </section>
      )}

      {!data ? <Loading error={error} /> : (
        <>
          <div className="mt-8 flex flex-wrap items-center gap-4">
            <p className="text-l">{t.quiz(data.quiz_due)}</p>
            {data.quiz_due > 0 && (
              <Link href="/knowledge/quiz" className="inline-flex min-h-11 items-center rounded-btn bg-brand px-5 font-semibold text-on-brand hover:bg-brand/90">
                {t.startQuiz}
              </Link>
            )}
          </div>

          <H2>{t.topics}</H2>
          <ul className="max-w-3xl divide-y divide-rule border-y border-rule">
            {data.topics.map((tp) => (
              <li key={tp.id}>
                <Link href={`/knowledge/${tp.id}`} className="flex min-h-12 flex-wrap items-baseline justify-between gap-x-4 py-3 hover:bg-paper-sunken">
                  <span className="text-l">{tp.title} <span className="text-ink-muted">· {tp.title_vi}</span></span>
                  <span className="text-s text-ink-muted">
                    {t.clusters(tp.clusters)}{tp.review_status !== "published" && <span className="text-pencil"> · {vi.common.draft}</span>}
                  </span>
                </Link>
              </li>
            ))}
          </ul>

          <H2>{t.saved}</H2>
          {data.favorites.length === 0 ? <Muted>{t.noSaved}</Muted> : (
            <ul className="max-w-3xl divide-y divide-rule border-y border-rule">
              {data.favorites.map((f) => (
                <li key={f.ref_id} className="py-2">
                  <Link href={`/knowledge/${f.topic_id}#c-${f.cluster_id}`} className="font-en underline decoration-rule underline-offset-4">{f.text}</Link>
                  <span className="ml-2 text-s text-ink-muted">{f.kind === "idea" ? t.reasoning : f.kind === "collocation" ? t.collocations : t.patterns}</span>
                </li>
              ))}
            </ul>
          )}
        </>
      )}
    </div>
  );
}
