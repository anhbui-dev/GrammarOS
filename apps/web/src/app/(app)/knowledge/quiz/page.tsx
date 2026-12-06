"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useState } from "react";
import { Button, H1, Loading, Muted, RuledInput, StatusLabel } from "@/components/ui";
import { api } from "@/lib/api";
import { vi } from "@/messages/vi";

const t = vi.quiz;

type Card = { id: string; kind: "idea" | "collocation"; claim?: string; meaning_vi?: string; pattern?: string; example_blank?: string };
type Answer = { attempt_id: string; result: string; card: Record<string, string>; max_rating: number };

export default function QuizPage() {
  const qc = useQueryClient();
  const { data, error } = useQuery({
    queryKey: ["quiz"], queryFn: () => api<{ items: Card[] }>("/knowledge/quiz"), staleTime: Infinity,
  });
  const [i, setI] = useState(0);
  if (!data) return <Loading error={error} />;
  const items = data.items;
  return (
    <div className="max-w-6xl">
      <H1>{t.title}</H1>
      {items.length === 0 || i >= items.length ? (
        <div className="space-y-4">
          <Muted>{items.length === 0 ? t.empty : t.done}</Muted>
          <Link href="/knowledge" className="underline underline-offset-4"
            onClick={() => qc.invalidateQueries({ queryKey: ["knowledge"] })}>{t.back}</Link>
        </div>
      ) : (
        <>
          <p className="mb-4 text-ink-muted">{vi.review.progress(i + 1, items.length)}</p>
          <QuizCard key={items[i].id} card={items[i]} onDone={() => setI((n) => n + 1)} />
        </>
      )}
    </div>
  );
}

function QuizCard({ card, onDone }: { card: Card; onDone: () => void }) {
  const [response, setResponse] = useState("");
  const [ans, setAns] = useState<Answer | null>(null);
  const check = async () => {
    if (!response.trim()) return;
    setAns(await api<Answer>(`/knowledge/quiz/${card.id}/answer`, { method: "POST", json: { response } }));
  };
  const rate = async (r: number) => {
    await api(`/knowledge/quiz/${card.id}/rate`, { method: "POST", json: { rating: r, attempt_id: ans!.attempt_id } });
    onDone();
  };
  return (
    <div className="max-w-[68ch] space-y-4">
      {card.kind === "idea" ? (
        <>
          <p className="font-en text-en">{card.claim}</p>
          <p className="text-ink-muted">{t.ideaAsk}</p>
        </>
      ) : (
        <>
          <p>{t.collocationAsk} <span className="font-semibold">{card.meaning_vi}</span></p>
          {card.pattern && <p className="font-mono text-s text-ink-muted">{card.pattern}</p>}
          {card.example_blank && <p className="font-en text-en">{card.example_blank}</p>}
        </>
      )}
      <RuledInput value={response} onChange={setResponse} label={t.yourAnswer} rows={card.kind === "idea" ? 4 : 1}
        onSubmit={ans ? undefined : check} autoFocus />
      {!ans ? (
        <Button variant="primary" onClick={check} disabled={!response.trim()}>{t.check}</Button>
      ) : (
        <div className="space-y-3 border-t border-rule pt-4">
          {ans.result !== "unclear" && <StatusLabel kind={ans.result === "correct" ? "ok" : "bad"}>{ans.result === "correct" ? t.correct : t.wrong}</StatusLabel>}
          {card.kind === "collocation" ? (
            <>
              <p className="font-en text-en font-semibold">{ans.card.phrase}</p>
              <p className="font-en">{ans.card.example}</p>
            </>
          ) : (
            <dl className="space-y-2">
              {(["mechanism", "consequence", "example", "limitation", "counterargument"] as const).map((k) => (
                <div key={k}><dt className="text-s text-ink-muted">{vi.knowledge.fields[k]}</dt><dd className="font-en">{ans.card[k]}</dd></div>
              ))}
            </dl>
          )}
          {card.kind === "idea" && <p className="text-ink-muted">{t.compare}</p>}
          <div className="flex flex-wrap gap-2" role="group" aria-label={vi.rating.prompt}>
            {[1, 2, 3, 4].map((r) => (
              <Button key={r} onClick={() => rate(r)} disabled={r > ans.max_rating}>{vi.rating.labels[r - 1]}</Button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
