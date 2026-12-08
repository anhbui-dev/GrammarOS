"use client";

import {
  BookOpen, ChartColumn, House, LayoutGrid, Lightbulb, LogOut, NotebookText, PenLine, Repeat2, Settings, WholeWord, Zap,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Suspense, useState } from "react";
import { ChatBubble } from "@/components/ChatBubble";
import { Sticker } from "@/components/Sticker";
import { api } from "@/lib/api";
import { vi } from "@/messages/vi";

const NAV = [
  ["/", vi.nav.home, House],
  ["/grammar", vi.nav.grammar, BookOpen],
  ["/lab", vi.nav.lab, Zap],
  ["/knowledge", vi.nav.knowledge, Lightbulb],
  ["/vocab", vi.nav.vocab, WholeWord],
  ["/writing", vi.nav.writing, PenLine],
  ["/review", vi.nav.review, Repeat2],
  ["/errors", vi.nav.errors, NotebookText],
  ["/progress", vi.nav.progress, ChartColumn],
  ["/settings", vi.nav.settings, Settings],
] as const;

// the phone bar holds the four daily places, in this order; everything else sits behind "Thêm"
const BAR: string[] = ["/", "/grammar", "/review", "/writing"];
const barItems = BAR.map((h) => NAV.find(([href]) => href === h)!);

const isActive = (path: string, href: string) => (href === "/" ? path === "/" : path.startsWith(href));

async function logout() {
  await api("/auth/logout", { method: "POST" });
  location.href = "/login";
}

function SideLinks() {
  const path = usePathname();
  return NAV.map(([href, label, Icon]) => (
    <Link key={href} href={href} aria-current={isActive(path, href) ? "page" : undefined}
      className={`flex min-h-11 items-center gap-3 rounded-btn px-3 ${isActive(path, href) ? "bg-leaf font-semibold" : "text-ink-muted hover:bg-surface hover:text-ink"}`}>
      <Icon aria-hidden="true" className="size-5 shrink-0" strokeWidth={1.9} />
      {label}
    </Link>
  ));
}

function BottomBar() {
  const path = usePathname();
  const [open, setOpen] = useState(false);
  const [shownPath, setShownPath] = useState(path);
  if (shownPath !== path) {
    setShownPath(path);
    setOpen(false);
  }
  const item = "flex min-h-14 flex-col items-center justify-center gap-1 text-s";
  const on = (active: boolean) => (active ? "font-semibold text-ink" : "text-ink-muted");
  const pill = (active: boolean) => `grid h-7 w-12 place-items-center rounded-pop ${active ? "bg-leaf" : ""}`;
  const more = open || !BAR.some((h) => isActive(path, h));
  return (
    <div className="fixed inset-x-0 bottom-0 z-30 border-t border-rule bg-surface md:hidden"
      onKeyDown={(e) => e.key === "Escape" && setOpen(false)}>
      {open && (
        <ul id="more-menu" className="grid grid-cols-3 gap-2 border-b border-rule p-3">
          {NAV.filter(([href]) => !BAR.includes(href)).map(([href, label, Icon]) => (
            <li key={href}>
              <Link href={href} onClick={() => setOpen(false)} aria-current={isActive(path, href) ? "page" : undefined}
                className={`${item} rounded-btn border border-rule ${isActive(path, href) ? "bg-leaf font-semibold" : ""}`}>
                <Icon aria-hidden="true" className="size-5" strokeWidth={1.9} />{label}
              </Link>
            </li>
          ))}
          <li>
            <button type="button" onClick={logout} className={`${item} w-full rounded-btn border border-rule`}>
              <LogOut aria-hidden="true" className="size-5" strokeWidth={1.9} />{vi.nav.logout}
            </button>
          </li>
        </ul>
      )}
      <nav aria-label={vi.nav.main} className="grid grid-cols-5 px-1 pb-1">
        {barItems.map(([href, label, Icon]) => {
          const active = !open && isActive(path, href);
          return (
            <Link key={href} href={href} aria-current={active ? "page" : undefined} className={`${item} ${on(active)}`}>
              <span className={pill(active)}><Icon aria-hidden="true" className="size-5" strokeWidth={1.9} /></span>
              {href === "/grammar" ? vi.nav.learn : label}
            </Link>
          );
        })}
        <button type="button" aria-expanded={open} aria-controls="more-menu" onClick={() => setOpen((v) => !v)} className={`${item} ${on(more)}`}>
          <span className={pill(more)}><LayoutGrid aria-hidden="true" className="size-5" strokeWidth={1.9} /></span>
          {vi.nav.more}
        </button>
      </nav>
    </div>
  );
}

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="mx-auto flex min-h-dvh max-w-[90rem]">
      <nav aria-label={vi.nav.main} className="sticky top-0 hidden h-dvh w-56 shrink-0 flex-col gap-0.5 overflow-y-auto border-r border-rule px-3 py-6 md:flex">
        <Link href="/" className="mb-4 flex items-center gap-2 px-2 font-display text-h3 font-semibold">
          <Sticker name="wave" className="size-10" />{vi.app}
        </Link>
        <Suspense><SideLinks /></Suspense>
        <button type="button" onClick={logout} className="mt-auto flex min-h-11 items-center gap-3 px-3 text-ink-muted hover:text-ink">
          <LogOut aria-hidden="true" className="size-5" strokeWidth={1.9} />{vi.nav.logout}
        </button>
      </nav>
      <main className="min-w-0 flex-1 px-5 pb-32 pt-8 md:px-10 md:pb-28">
        <Suspense>{children}</Suspense>
      </main>
      <Suspense><ChatBubble /></Suspense>
      <Suspense><BottomBar /></Suspense>
    </div>
  );
}
