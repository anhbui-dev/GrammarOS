"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Button, H1, Muted } from "@/components/ui";
import { api } from "@/lib/api";
import { vi } from "@/messages/vi";

const field = "w-full min-h-11 rounded-input border border-rule bg-paper-sunken px-3";

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const [email, setEmail] = useState("");
  const [pw, setPw] = useState("");
  const [pw2, setPw2] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [closed, setClosed] = useState(false);
  const reg = mode === "register";

  useEffect(() => {
    if (reg) api<{ registration_open: boolean }>("/auth/config").then((c) => setClosed(!c.registration_open));
  }, [reg]);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    if (reg && pw.length < 8) return setErr(vi.register.tooShort);
    if (reg && pw !== pw2) return setErr(vi.register.mismatch);
    setBusy(true);
    try {
      await api(reg ? "/auth/register" : "/auth/login", { method: "POST", json: { email, password: pw } });
      location.href = reg ? "/onboarding" : "/"; // full reload: drop any cached data of a previous account
    } catch (x) {
      setErr(x instanceof Error ? x.message : String(x));
      setBusy(false);
    }
  };

  return (
    <main className="mx-auto max-w-sm px-5 pt-24">
      <p className="mb-8 text-h3 font-semibold">{vi.app}</p>
      <H1>{reg ? vi.register.title : vi.login.title}</H1>
      {reg && closed ? <Muted>{vi.register.closed}</Muted> : (
        <form onSubmit={submit} className="space-y-4">
          <label className="block">
            <span className="mb-1 block">{vi.login.email}</span>
            <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} autoFocus
              autoComplete="email" className={field} />
          </label>
          <label className="block">
            <span className="mb-1 block">{reg ? vi.register.password : vi.login.password}</span>
            <input type="password" required value={pw} onChange={(e) => setPw(e.target.value)}
              autoComplete={reg ? "new-password" : "current-password"} minLength={reg ? 8 : undefined} className={field} />
          </label>
          {reg && (
            <label className="block">
              <span className="mb-1 block">{vi.register.confirm}</span>
              <input type="password" required value={pw2} onChange={(e) => setPw2(e.target.value)}
                autoComplete="new-password" className={field} />
            </label>
          )}
          {err && <p className="text-red-pen" role="alert">{err}</p>}
          <Button variant="primary" type="submit" disabled={busy || !email || !pw}>
            {reg ? vi.register.submit : vi.login.submit}
          </Button>
        </form>
      )}
      <p className="mt-8 text-ink-muted">
        {reg ? vi.register.haveAccount : vi.login.noAccount}{" "}
        <Link href={reg ? "/login" : "/register"} className="text-ink underline underline-offset-4">
          {reg ? vi.register.toLogin : vi.login.toRegister}
        </Link>
      </p>
    </main>
  );
}
