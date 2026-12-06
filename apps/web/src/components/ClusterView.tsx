"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button, H3 } from "@/components/ui";
import { type Cluster, type Draft, api } from "@/lib/api";
import { vi } from "@/messages/vi";

const t = vi.knowledge;
const REASONING = ["mechanism", "consequence", "example", "limitation", "counterargument"] as const;

function SaveToggle({ refId, saved, label }: { refId: string; saved: boolean; label: string }) {
  const [on, setOn] = useState(saved);
  const toggle = async () => {
    if (on) await api(`/knowledge/favorites/${encodeURIComponent(refId)}`, { method: "DELETE" });
    else await api("/knowledge/favorites", { method: "POST", json: { ref_id: refId } });
    setOn(!on);
  };
  return (
    <button type="button" onClick={toggle} aria-pressed={on} aria-label={`${on ? t.unsave : t.save}: ${label}`}
      className={`min-h-11 shrink-0 px-2 text-s underline-offset-4 ${on ? "font-semibold text-ink" : "text-ink-muted underline hover:text-ink"}`}>
      {on ? t.savedMark : t.save}
    </button>
  );
}

/** One idea cluster, split into knowledge / reasoning / language (PRD 6). */
export function ClusterView({ c }: { c: Cluster }) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const write = async () => {
    setBusy(true);
    const d = await api<Draft>("/writing/drafts", { method: "POST", json: { cluster_id: c.id, mode: "paragraph" } });
    router.push(`/writing/${d.id}`);
  };
  return (
    <article className="max-w-[68ch] border-t border-rule py-6" aria-labelledby={`c-${c.id}`}>
      <div className="flex items-start justify-between gap-4">
        <p id={`c-${c.id}`} className="font-en text-en">{c.claim}</p>
        <SaveToggle refId={c.id} saved={c.favorite} label={c.claim} />
      </div>
      <p className="mt-1 text-s text-ink-muted">
        {t.essayTypes}: {c.essay_types.map((e) => t.essayTypeNames[e] ?? e).join(", ")}
      </p>

      <H3>{t.knowledge}</H3>
      <p>{c.explanation}</p>

      <H3>{t.reasoning}</H3>
      <dl className="space-y-2">
        {REASONING.map((k) => (
          <div key={k}>
            <dt className="text-s text-ink-muted">{t.fields[k]}</dt>
            <dd className="font-en text-l">{c[k]}</dd>
          </div>
        ))}
      </dl>

      <H3>{t.language}</H3>
      <p className="text-s text-ink-muted">{t.collocations}</p>
      <ul className="divide-y divide-rule">
        {c.collocations.map((x) => (
          <li key={x.id} className="flex items-start justify-between gap-4 py-2">
            <div className="min-w-0">
              <p><span className="font-en font-semibold">{x.phrase}</span> · {x.meaning_vi}</p>
              {x.example && <p className="font-en text-ink-muted">{x.example}</p>}
            </div>
            <SaveToggle refId={x.id} saved={x.favorite} label={x.phrase} />
          </li>
        ))}
      </ul>
      {c.sentence_patterns.length > 0 && (
        <>
          <p className="mt-4 text-s text-ink-muted">{t.patterns}</p>
          <ul className="divide-y divide-rule">
            {c.sentence_patterns.map((x) => (
              <li key={x.id} className="flex items-start justify-between gap-4 py-2">
                <div className="min-w-0">
                  <p><span className="font-mono text-s">{x.pattern}</span> · {t.functions[x.function] ?? x.function}</p>
                  {x.example && <p className="font-en text-ink-muted">{x.example}</p>}
                </div>
                <SaveToggle refId={x.id} saved={x.favorite} label={x.pattern} />
              </li>
            ))}
          </ul>
        </>
      )}

      <details className="mt-4">
        <summary className="min-h-11 cursor-pointer py-2 text-ink-muted hover:text-ink">{t.frame}</summary>
        <ol className="list-decimal space-y-1 pl-6">{c.planning_frame.map((f) => <li key={f}>{f}</li>)}</ol>
      </details>
      {c.grammar.length > 0 && (
        <p className="mt-2">
          <span className="text-ink-muted">{t.grammarLinks}: </span>
          {c.grammar.map((g, i) => (
            <span key={g.id}>{i > 0 && ", "}<Link href={`/grammar/${g.id}`} className="underline underline-offset-4">{g.title}</Link></span>
          ))}
        </p>
      )}
      {c.questions.length > 0 && (
        <div className="mt-2">
          <p className="text-s text-ink-muted">{t.questions}</p>
          {c.questions.map((q) => <p key={q} className="font-en">{q}</p>)}
        </div>
      )}
      <div className="mt-4"><Button onClick={write} disabled={busy}>{t.writeParagraph}</Button></div>
    </article>
  );
}
