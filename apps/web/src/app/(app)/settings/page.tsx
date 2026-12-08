"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Button, H1, H2, Loading, Muted } from "@/components/ui";
import { play, setSound, soundOn } from "@/lib/sound";
import { type AiUsage, api } from "@/lib/api";
import { vi } from "@/messages/vi";

type Me = { email: string; is_admin: boolean; settings: Record<string, string | number | boolean | null>; onboarded: boolean; ai: AiUsage; telegram_ready: boolean };
type Queue = {
  candidates: { id: string; exercise_id: string; text: string }[];
  reports: { id: string; kind: string; ref_id: string; note: string }[];
};

const field = "min-h-11 rounded-input border border-rule bg-paper-sunken px-3";

function ThemePicker() {
  // only rendered after /me loads on the client, so reading localStorage here cannot mismatch the server HTML
  const [theme, setTheme] = useState(() => localStorage.getItem("theme") ?? "system");
  const pick = (v: string) => {
    setTheme(v);
    if (v === "system") {
      localStorage.removeItem("theme");
      document.documentElement.removeAttribute("data-theme");
    } else {
      localStorage.setItem("theme", v);
      document.documentElement.setAttribute("data-theme", v);
    }
  };
  const [sound, setSoundState] = useState(soundOn);
  return (
    <>
    <label className="grid max-w-md gap-1">{vi.settings.theme}
      <select className={field} value={theme} onChange={(e) => pick(e.target.value)}>
        {(["system", "light", "dark"] as const).map((k) => <option key={k} value={k}>{vi.settings.themes[k]}</option>)}
      </select>
    </label>
    <label className="mt-3 flex min-h-11 items-center gap-3">
      <input type="checkbox" className="size-4 accent-[var(--brand)]" checked={sound}
        onChange={(e) => { setSound(e.target.checked); setSoundState(e.target.checked); if (e.target.checked) play("ok"); }} />
      {vi.settings.sound}
    </label>
    </>
  );
}

export default function SettingsPage() {
  const qc = useQueryClient();
  const { data, error } = useQuery({ queryKey: ["me"], queryFn: () => api<Me>("/me") });
  const queue = useQuery({
    queryKey: ["admin"], queryFn: () => api<Queue>("/admin/review-queue"), enabled: data?.is_admin === true,
  });
  const [msg, setMsg] = useState("");
  if (!data) return <Loading error={error} />;
  const s = data.settings;

  const save = async (patch: Record<string, unknown>) => {
    await api("/settings", { method: "PUT", json: patch });
    qc.invalidateQueries();
    setMsg(vi.common.saved);
  };
  const importFile = async (f: File) => {
    if (!confirm(vi.settings.importConfirm)) return;
    try {
      await api("/data/import", { method: "POST", json: JSON.parse(await f.text()) });
      qc.invalidateQueries();
      setMsg(vi.settings.importDone);
    } catch (e) {
      setMsg(e instanceof Error ? e.message : String(e));
    }
  };

  return (
    <div className="max-w-3xl">
      <H1>{vi.settings.title}</H1>
      <Muted className="mb-4">{vi.settings.account(data.email)}</Muted>
      {msg && <p role="status" className="mb-4 text-green-pen">{msg}</p>}

      <H2>{vi.settings.look}</H2>
      <ThemePicker />

      <H2>{vi.settings.study}</H2>
      <div className="grid max-w-md gap-4">
        <label className="grid gap-1">{vi.settings.dailyMinutes}
          <select className={field} value={String(s.daily_minutes ?? 30)} onChange={(e) => save({ daily_minutes: Number(e.target.value) })}>
            {[15, 30, 60].map((m) => <option key={m} value={m}>{vi.home.minutes(m)}</option>)}
          </select>
        </label>
        <label className="grid gap-1">{vi.settings.examType}
          <select className={field} value={String(s.exam_type ?? "")} onChange={(e) => save({ exam_type: e.target.value })}>
            <option value="" disabled>—</option>
            <option value="academic">{vi.settings.academic}</option>
            <option value="general">{vi.settings.general}</option>
          </select>
        </label>
        <label className="grid gap-1">{vi.settings.targetBand}
          <input type="number" min={4} max={9} step={0.5} className={field} defaultValue={String(s.target_band ?? 7)}
            onBlur={(e) => save({ target_band: Number(e.target.value) })} />
        </label>
        <label className="grid gap-1">{vi.settings.examDate}
          <input type="date" className={field} defaultValue={String(s.exam_date ?? "")}
            onBlur={(e) => e.target.value && save({ exam_date: e.target.value })} />
        </label>
        <label className="grid gap-1">{vi.settings.spelling}
          <select className={field} value={String(s.spelling_variety ?? "en-GB")} onChange={(e) => save({ spelling_variety: e.target.value })}>
            <option value="en-GB">{vi.settings.gb}</option>
            <option value="en-US">{vi.settings.us}</option>
          </select>
        </label>
      </div>

      <H2>{vi.settings.password}</H2>
      <PasswordForm />

      <H2>{vi.settings.remind}</H2>
      <Muted className="mb-3 max-w-[68ch] break-words">{vi.settings.remindIntro}</Muted>
      <div className="grid max-w-md gap-4">
        <label className="grid gap-1">{vi.settings.chatId}
          <input inputMode="numeric" className={field} defaultValue={String(s.telegram_chat_id ?? "")}
            onBlur={(e) => e.target.value !== String(s.telegram_chat_id ?? "") && save({ telegram_chat_id: e.target.value.trim() })
              .catch((x) => setMsg(x instanceof Error ? x.message : String(x)))} />
        </label>
        <label className="grid gap-1">{vi.settings.remindAt}
          {/* whole hours only: the server is woken once an hour */}
          <select className={field} value={String(s.reminder_time ?? "20:00")} onChange={(e) => save({ reminder_time: e.target.value })}>
            {Array.from({ length: 18 }, (_, i) => `${String(i + 6).padStart(2, "0")}:00`).map((h) => <option key={h}>{h}</option>)}
          </select>
        </label>
      </div>
      {!data.telegram_ready && <p className="mt-2 text-pencil">{vi.settings.noBot}</p>}

      <H2>{vi.settings.ai}</H2>
      <label className="flex min-h-11 items-center gap-3">
        <input type="checkbox" className="size-4 accent-[var(--ink)]" checked={s.ai_enabled !== false}
          onChange={(e) => save({ ai_enabled: e.target.checked })} />
        {vi.settings.aiEnabled}
      </label>
      <Muted className="max-w-[68ch]">{vi.settings.aiPrivacy}</Muted>
      <p className="mt-2">
        {data.ai.configured
          ? vi.settings.aiCalls(data.ai.calls_today)
          : vi.settings.aiMissing}
      </p>

      <H2>{vi.settings.data}</H2>
      <div className="flex flex-col items-start gap-1">
        <a href="/api/v1/data/export" className="min-h-11 py-2 underline underline-offset-4">{vi.settings.exportJson}</a>
        {["attempts", "error_records", "review_logs", "benchmark_essays"].map((t) => (
          <a key={t} href={`/api/v1/data/export.csv?table=${t}`} className="min-h-11 py-2 underline underline-offset-4">{vi.settings.exportCsv(t)}</a>
        ))}
        <label className="min-h-11 cursor-pointer py-2 underline underline-offset-4">
          {vi.settings.importJson}
          <input type="file" accept="application/json" className="sr-only" onChange={(e) => e.target.files?.[0] && importFile(e.target.files[0])} />
        </label>
        <Button variant="text" className="text-red-pen" onClick={async () => {
          if (!confirm(vi.settings.deleteConfirm)) return;
          await api("/data", { method: "DELETE" });
          qc.invalidateQueries();
          setMsg(vi.settings.deleted);
        }}>{vi.settings.deleteAll}</Button>
      </div>

      {data.is_admin && <H2>{vi.settings.queue}</H2>}
      {!data.is_admin ? null : !queue.data ? <Loading error={queue.error} />
        : !queue.data.candidates.length && !queue.data.reports.length ? <Muted>{vi.settings.noQueue}</Muted> : (
          <>
            {queue.data.candidates.length > 0 && <p className="mb-2 text-ink-muted">{vi.settings.candidates}</p>}
            <ul className="divide-y divide-rule border-y border-rule">
              {queue.data.candidates.map((c) => (
                <li key={c.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                  <span><span className="font-en">{c.text}</span><span className="block font-mono text-s text-ink-muted">{c.exercise_id}</span></span>
                  <span className="flex gap-4">
                    {[[true, vi.settings.accept], [false, vi.settings.reject]].map(([accept, label]) => (
                      <Button key={String(label)} variant="text" onClick={async () => {
                        await api(`/admin/candidates/${c.id}`, { method: "POST", json: { accept } });
                        queue.refetch();
                      }}>{label as string}</Button>
                    ))}
                  </span>
                </li>
              ))}
            </ul>
            {queue.data.reports.length > 0 && <p className="mb-2 mt-6 text-ink-muted">{vi.settings.reports}</p>}
            <ul className="divide-y divide-rule border-y border-rule">
              {queue.data.reports.map((r) => (
                <li key={r.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                  <span>{r.note || r.kind}<span className="block font-mono text-s text-ink-muted">{r.ref_id}</span></span>
                  <Button variant="text" onClick={async () => { await api(`/admin/reports/${r.id}/close`, { method: "POST" }); queue.refetch(); }}>
                    {vi.settings.close}
                  </Button>
                </li>
              ))}
            </ul>
          </>
        )}
    </div>
  );
}

function PasswordForm() {
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  return (
    <form className="grid max-w-md gap-4"
      onSubmit={async (e) => {
        e.preventDefault();
        const form = e.currentTarget;
        try {
          await api("/auth/password", { method: "POST", json: Object.fromEntries(new FormData(form)) });
          form.reset();
          setMsg({ ok: true, text: vi.settings.passwordChanged });
        } catch (x) {
          setMsg({ ok: false, text: x instanceof Error ? x.message : String(x) });
        }
      }}>
      <label className="grid gap-1">{vi.settings.currentPassword}
        <input name="current" type="password" required autoComplete="current-password" className={field} />
      </label>
      <label className="grid gap-1">{vi.settings.newPassword}
        <input name="new" type="password" required minLength={8} autoComplete="new-password" className={field} />
      </label>
      <Button type="submit">{vi.settings.changePassword}</Button>
      {msg && <p role={msg.ok ? "status" : "alert"} className={msg.ok ? "" : "text-red-pen"}>{msg.text}</p>}
    </form>
  );
}
