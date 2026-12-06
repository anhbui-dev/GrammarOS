"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Suspense } from "react";
import { ChatBubble } from "@/components/ChatBubble";
import { api } from "@/lib/api";
import { vi } from "@/messages/vi";

const NAV = [
  ["/", vi.nav.home],
  ["/grammar", vi.nav.grammar],
  ["/lab", vi.nav.lab],
  ["/knowledge", vi.nav.knowledge],
  ["/vocab", vi.nav.vocab],
  ["/writing", vi.nav.writing],
  ["/review", vi.nav.review],
  ["/errors", vi.nav.errors],
  ["/progress", vi.nav.progress],
  ["/settings", vi.nav.settings],
] as const;

function NavLinks({ mobile }: { mobile?: boolean }) {
  const path = usePathname();
  const active = (href: string) => (href === "/" ? path === "/" : path.startsWith(href));
  return NAV.map(([href, label]) => (
    <Link key={href} href={href} aria-current={active(href) ? "page" : undefined}
      className={mobile
        ? `flex min-h-12 shrink-0 grow items-center justify-center px-3 text-s ${active(href) ? "font-semibold underline decoration-2 underline-offset-4" : "text-ink-muted"}`
        : `py-2 underline-offset-[6px] ${active(href) ? "underline decoration-ink decoration-2" : "text-ink-muted hover:text-ink"}`}>
      {label}
    </Link>
  ));
}

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="mx-auto flex min-h-dvh max-w-[90rem]">
      <nav aria-label="Điều hướng chính" className="hidden md:flex w-48 shrink-0 flex-col gap-1 px-6 py-8">
        <Link href="/" className="mb-6 text-h3 font-semibold">{vi.app}</Link>
        <Suspense><NavLinks /></Suspense>
        <button type="button" className="mt-auto py-2 text-left text-ink-muted hover:text-ink"
          onClick={async () => { await api("/auth/logout", { method: "POST" }); location.href = "/login"; }}>
          {vi.nav.logout}
        </button>
      </nav>
      <main className="min-w-0 flex-1 px-5 pb-28 pt-8 md:px-10 md:pb-24">
        <Suspense>{children}</Suspense>
      </main>
      <Suspense><ChatBubble /></Suspense>
      <nav aria-label="Điều hướng chính" className="fixed inset-x-0 bottom-0 z-10 flex overflow-x-auto border-t border-rule bg-paper md:hidden">
        <Suspense><NavLinks mobile /></Suspense>
      </nav>
    </div>
  );
}
