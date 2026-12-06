"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ClusterView } from "@/components/ClusterView";
import { H1, H2, Loading, Muted } from "@/components/ui";
import { type Cluster, api } from "@/lib/api";
import { vi } from "@/messages/vi";

const t = vi.knowledge;

type TopicData = {
  id: string;
  title: string;
  title_vi: string;
  review_status: string;
  reviewer_note: string;
  core_concepts: { term: string; meaning_vi: string }[];
  sources: { id: string; publisher: string; title: string; url: string }[];
  clusters: Cluster[];
  prompts: { id: string; task: string; kind: string; text: string }[];
};

export default function TopicPage() {
  const { id } = useParams<{ id: string }>();
  const { data, error } = useQuery({ queryKey: ["topic", id], queryFn: () => api<TopicData>(`/knowledge/topics/${id}`) });
  if (!data) return <Loading error={error} />;
  return (
    <div className="max-w-6xl">
      <p className="mb-2"><Link href="/knowledge" className="text-ink-muted underline underline-offset-4">{t.title}</Link></p>
      <H1>{data.title} <span className="text-ink-muted font-normal">· {data.title_vi}</span></H1>
      {data.review_status !== "published" && <p className="-mt-4 mb-6 max-w-[68ch] text-pencil">{vi.common.draft}. {data.reviewer_note}</p>}

      <H2>{t.concepts}</H2>
      <dl className="max-w-[68ch] space-y-2">
        {data.core_concepts.map((c) => (
          <div key={c.term}><dt className="font-en font-semibold">{c.term}</dt><dd>{c.meaning_vi}</dd></div>
        ))}
      </dl>

      <H2>{t.reasoning}</H2>
      {data.clusters.map((c) => <ClusterView key={c.id} c={c} />)}

      {data.prompts.length > 0 && (
        <>
          <H2>{t.prompts}</H2>
          <ul className="max-w-[68ch] space-y-2">
            {data.prompts.map((p) => <li key={p.id} className="font-en">{p.text}</li>)}
          </ul>
          <p className="mt-2"><Link href="/writing" className="underline underline-offset-4">{vi.nav.writing}</Link></p>
        </>
      )}
      {data.sources.length > 0 && (
        <>
          <H2>{t.sources}</H2>
          <Muted>
            {data.sources.map((s, i) => (
              <span key={s.id}>{i > 0 && ", "}<a href={s.url} target="_blank" rel="noreferrer" className="underline">{s.publisher}: {s.title}</a></span>
            ))}
          </Muted>
        </>
      )}
    </div>
  );
}
