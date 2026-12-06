"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Button, H1, H2, H3, Loading, Muted, RuledInput, StatusLabel } from "@/components/ui";
import { api } from "@/lib/api";
import { vi } from "@/messages/vi";

const t = vi.vocab;
const field = "min-h-11 rounded-input border border-rule bg-paper-sunken px-3";

type Chunk = {
  id: string;
  source_text: string;
  chunk: string;
  converted: boolean;
  pos: string;
  meaning_vi: string;
  example: string;
  topic_id: string | null;
  my_sentence: string | null;
  due_at: string | null;
};
type Bank = { topics: { id: string; title: string }[]; chunks: Chunk[]; due: number };
type Round = { topic_id: string | null; chunks: Chunk[]; question: string };
type Checked = {
  errors: { wrong: string; fix: string; explanation_vi: string }[];
  chunks: { id: string; used: boolean; correct: boolean; comment_vi: string }[];
  better: string;
  comment_vi: string;
};

const msg = (e: unknown) => (e instanceof Error ? e.message : vi.common.loadFailed);

export default function VocabPage() {
  const qc = useQueryClient();
  const { data, error } = useQuery({ queryKey: ["vocab"], queryFn: () => api<Bank>("/vocab") });
  const refresh = () => qc.invalidateQueries({ queryKey: ["vocab"] });
  const [topic, setTopic] = useState(""); // "" all, a topic id, or OTHER
  if (!data) return <Loading error={error} />;
  const title = (id: string | null) => data.topics.find((x) => x.id === id)?.title ?? t.other;
  return (
    <div className="max-w-6xl">
      <H1>{t.title}</H1>
      <Muted className="mb-6 max-w-[68ch]">{t.intro}</Muted>
      <AddForm onAdded={refresh} />
      <Practice bank={data} title={title} topic={topic} setTopic={setTopic} onChecked={refresh} />
      <BankList key={topic} bank={data} title={title} topic={topic} onChange={refresh} />
    </div>
  );
}

function AddForm({ onAdded }: { onAdded: () => void }) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  const add = async () => {
    if (!text.trim() || busy) return;
    setBusy(true);
    setNote(t.adding);
    try {
      const r = await api<{ added: Chunk[]; skipped: string[] }>("/vocab", { method: "POST", json: { text } });
      setNote([t.added(r.added.length), r.skipped.length ? t.skipped(r.skipped.join(", ")) : ""].join(" "));
      setText("");
      onAdded();
    } catch (e) {
      setNote(msg(e)); // the text stays in the box, so nothing typed is lost
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="space-y-3">
      <RuledInput value={text} onChange={setText} label={t.addLabel} rows={3} onSubmit={add} />
      <div className="flex flex-wrap items-center gap-3">
        <Button variant="primary" onClick={add} disabled={!text.trim() || busy}>{t.add}</Button>
        <p role="status" className="text-ink-muted">{note}</p>
      </div>
    </div>
  );
}

const OTHER = "other";
const PAGE = 20;
const matches = (c: Chunk, topic: string) => !topic || (topic === OTHER ? c.topic_id === null : c.topic_id === topic);

function Practice({ bank, title, topic, setTopic, onChecked }: {
  bank: Bank; title: (id: string | null) => string; topic: string; setTopic: (v: string) => void; onChecked: () => void;
}) {
  const [round, setRound] = useState<Round | null>(null);
  const [text, setText] = useState("");
  const [res, setRes] = useState<Checked | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const used = [...new Set(bank.chunks.map((c) => c.topic_id))];
  if (!bank.chunks.length) return null;

  const start = async (tp = topic) => {
    setRes(null);
    setText("");
    setErr("");
    const qs = tp ? `?topic_id=${encodeURIComponent(tp)}` : "";
    setRound(await api<Round>(`/vocab/practice${qs}`));
  };
  // the topic filters the saved list below and, once a round is open, picks its chunks too
  const pick = (v: string) => {
    setTopic(v);
    if (round) void start(v);
  };
  const check = async () => {
    if (!round || !text.trim() || busy) return;
    setBusy(true);
    setErr("");
    try {
      setRes(await api<Checked>("/vocab/practice", {
        method: "POST", json: { chunk_ids: round.chunks.map((c) => c.id), text, question: round.question },
      }));
      onChecked();
    } catch (e) {
      setErr(msg(e));
    } finally {
      setBusy(false);
    }
  };
  const verdict = (id: string) => res?.chunks.find((r) => r.id === id);

  return (
    <section aria-labelledby="practice">
      <H2 id="practice">{t.practice}</H2>
      <Muted className="mb-3 max-w-[68ch]">{t.practiceIntro} {t.due(bank.due)}</Muted>
      <div className="mb-4 flex flex-wrap items-end gap-3">
        <label className="flex flex-col gap-1">
          <span className="text-s text-ink-muted">{t.topicPick}</span>
          <select value={topic} onChange={(e) => pick(e.target.value)} className={field}>
            <option value="">{t.topicAuto}</option>
            {used.filter(Boolean).map((id) => <option key={id} value={id!}>{title(id)}</option>)}
            {used.includes(null) && <option value={OTHER}>{t.other}</option>}
          </select>
        </label>
        <Button onClick={() => start()}>{round ? t.another : t.start}</Button>
      </div>
      {round && (round.chunks.length === 0 ? <Muted>{t.nothing}</Muted> : (
        <div className="max-w-[68ch] space-y-4">
          <p className="text-s text-ink-muted">{title(round.topic_id)}</p>
          <ul className="space-y-2">
            {round.chunks.map((c) => {
              const v = verdict(c.id);
              return (
                <li key={c.id} className="break-words">
                  <span className="font-en text-en font-semibold">{c.chunk}</span>
                  <span className="text-ink-muted"> · {c.meaning_vi}</span>
                  {v && (
                    <span className="mt-1 flex flex-wrap items-baseline gap-2">
                      <StatusLabel kind={v.used && v.correct ? "ok" : "bad"}>
                        {!v.used ? t.missing : v.correct ? t.usedOk : t.usedBad}
                      </StatusLabel>
                      <span>{v.comment_vi}</span>
                    </span>
                  )}
                </li>
              );
            })}
          </ul>
          {round.question && (
            <div>
              <p className="text-s text-ink-muted">{t.question}</p>
              <p className="font-en text-en">{round.question}</p>
            </div>
          )}
          <RuledInput value={text} onChange={setText} label={t.answerLabel} rows={4} onSubmit={res ? undefined : check} />
          {!res && <Button variant="primary" onClick={check} disabled={!text.trim() || busy}>{busy ? t.checking : t.check}</Button>}
          {err && <p role="alert" className="text-red-pen">{err}</p>}
          {res && (
            <div className="space-y-3 border-t border-rule pt-4" role="status">
              {res.errors.length > 0 && (
                <div>
                  <H3>{t.errors}</H3>
                  <ul className="space-y-2">
                    {res.errors.map((e, i) => (
                      <li key={i} className="break-words">
                        <span className="font-en text-red-pen line-through">{e.wrong}</span>{" → "}
                        <span className="font-en text-green-pen">{e.fix}</span>
                        <span className="block text-ink-muted">{e.explanation_vi}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              <p>{res.comment_vi}</p>
              <div>
                <p className="text-s text-ink-muted">{t.better}</p>
                <p className="font-en text-en">{res.better}</p>
              </div>
            </div>
          )}
        </div>
      ))}
    </section>
  );
}

function BankList({ bank, title, topic, onChange }: {
  bank: Bank; title: (id: string | null) => string; topic: string; onChange: () => void;
}) {
  const [page, setPage] = useState(0); // reset by key={topic} on the parent
  // shortcut: the whole bank is loaded and paged here; page on the server if banks grow past a few thousand
  const order = [...bank.topics.map((x) => x.id as string | null), null];
  const shown = bank.chunks
    .filter((c) => matches(c, topic))
    .sort((a, b) => order.indexOf(a.topic_id) - order.indexOf(b.topic_id));
  const pages = Math.max(1, Math.ceil(shown.length / PAGE));
  const p = Math.min(page, pages - 1);
  const slice = shown.slice(p * PAGE, (p + 1) * PAGE);
  const groups = order
    .map((id) => ({ id, items: slice.filter((c) => c.topic_id === id), all: shown.filter((c) => c.topic_id === id).length }))
    .filter((g) => g.items.length);
  const move = async (c: Chunk, topic_id: string) => {
    await api(`/vocab/${c.id}`, { method: "PATCH", json: { topic_id: topic_id || null } });
    onChange();
  };
  const remove = async (c: Chunk) => {
    if (!confirm(t.removeConfirm(c.chunk))) return;
    await api(`/vocab/${c.id}`, { method: "DELETE" });
    onChange();
  };
  return (
    <section aria-labelledby="bank">
      <H2 id="bank">{t.bank}</H2>
      {!groups.length && <Muted>{t.empty}</Muted>}
      {groups.map((g) => (
        <div key={g.id ?? "other"}>
          <H3>{title(g.id)} <span className="text-s font-normal text-ink-muted">· {t.count(g.all)}</span></H3>
          <ul className="divide-y divide-rule border-y border-rule">
            {g.items.map((c) => (
              <li key={c.id} className="grid gap-2 py-3 md:grid-cols-[minmax(0,1fr)_auto] md:gap-6">
                <div className="min-w-0 space-y-1 break-words">
                  <p>
                    <span className="font-en text-en font-semibold">{c.chunk}</span>
                    {c.converted && <span className="text-s text-ink-muted"> · {t.fromWord(c.source_text)}</span>}
                  </p>
                  <p><span className="text-s text-ink-muted">{c.pos}</span> · {c.meaning_vi}</p>
                  <p className="font-en italic">{c.example}</p>
                  {c.my_sentence && <p className="text-s"><span className="text-ink-muted">{t.mySentence}: </span><span className="font-en">{c.my_sentence}</span></p>}
                </div>
                <div className="flex flex-wrap items-center gap-2 md:flex-col md:items-end">
                  {c.due_at && <span className="text-s text-ink-muted">{t.nextReview(new Date(c.due_at).toLocaleDateString("vi-VN"))}</span>}
                  <label>
                    <span className="sr-only">{t.move}</span>
                    <select value={c.topic_id ?? ""} onChange={(e) => move(c, e.target.value)} className={`${field} max-w-48`}>
                      {bank.topics.map((x) => <option key={x.id} value={x.id}>{x.title}</option>)}
                      <option value="">{t.other}</option>
                    </select>
                  </label>
                  <Button variant="text" onClick={() => remove(c)}>{t.remove}</Button>
                </div>
              </li>
            ))}
          </ul>
        </div>
      ))}
      {pages > 1 && (
        <nav aria-label={t.pager} className="mt-4 flex flex-wrap items-center gap-3">
          <Button onClick={() => setPage(p - 1)} disabled={p === 0}>{t.prev}</Button>
          <span className="text-ink-muted">{t.pageOf(p + 1, pages, shown.length)}</span>
          <Button onClick={() => setPage(p + 1)} disabled={p >= pages - 1}>{t.next}</Button>
        </nav>
      )}
    </section>
  );
}
