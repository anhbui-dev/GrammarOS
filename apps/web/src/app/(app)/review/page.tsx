"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { ErrorRewrite, ExerciseRunner } from "@/components/ExerciseRunner";
import { Sticker } from "@/components/Sticker";
import { H1, Loading, Muted } from "@/components/ui";
import { type QueueItem, api } from "@/lib/api";
import { vi } from "@/messages/vi";

const KIND = (it: QueueItem) =>
  it.item_type === "error" ? vi.review.error
    : it.item_type === "concept" ? vi.review.concept
    : it.facet === "production" ? vi.review.skillProduction : vi.review.skillRecognition;

export default function ReviewPage() {
  const qc = useQueryClient();
  // Snapshot the queue once per visit so items do not reshuffle while answering.
  const { data, error } = useQuery({
    queryKey: ["queue"], queryFn: () => api<{ items: QueueItem[]; catch_up: boolean }>("/review/queue"),
    staleTime: Infinity, gcTime: 0,
  });
  const [i, setI] = useState(0);
  if (!data) return <Loading error={error} />;
  const items = data.items;
  const next = () => {
    setI((n) => n + 1);
    qc.invalidateQueries({ queryKey: ["home"] });
  };

  return (
    <div className="max-w-6xl">
      <H1>{vi.review.title}</H1>
      {data.catch_up && <Muted className="mb-4 max-w-[68ch]">{vi.home.catchUp}</Muted>}
      {items.length === 0 ? <><Sticker name="relax" className="mb-3 size-36" /><Muted>{vi.review.empty}</Muted></>
        : i >= items.length ? <><Sticker name="party" className="pop-in mb-3 size-36" /><p className="text-l">{vi.review.done}</p></>
        : (
          <>
            {/* Skill name is shown, grammar name is not: retrieval from context, not from the label (3B) */}
            <p className="mb-4 text-ink-muted">
              {vi.review.progress(i + 1, items.length)}. {KIND(items[i])}
              {items[i].recurring && <span className="text-red-pen">. {vi.review.recurring}</span>}
            </p>
            {items[i].error ? (
              <ErrorRewrite key={items[i].id} error={items[i].error!}
                review={{ itemId: items[i].id, nextIn: items[i].next_in }} onDone={next} />
            ) : (
              <ExerciseRunner key={items[i].id} exercise={items[i].exercise!} context="review"
                review={{ itemId: items[i].id, nextIn: items[i].next_in }} onDone={next} />
            )}
          </>
        )}
    </div>
  );
}
