"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { GuideView } from "@/components/MethodGuide";
import { H1, H2, Loading, Muted } from "@/components/ui";
import { type Guide, api } from "@/lib/api";
import { vi } from "@/messages/vi";

const t = vi.writing;

/** Every method guide: general Task 1 / letter / Task 2 first, then each kind. */
export default function MethodPage() {
  const { data, error } = useQuery({ queryKey: ["guides"], queryFn: () => api<{ items: Guide[] }>("/writing/guides") });
  return (
    <div className="max-w-6xl">
      <p className="mb-2"><Link href="/writing" className="text-ink-muted underline underline-offset-4">{t.title}</Link></p>
      <H1>{t.method.title}</H1>
      <Muted className="mb-6 max-w-[68ch]">{t.method.intro}</Muted>
      {!data ? <Loading error={error} /> : (
        <>
          <nav className="mb-8 flex max-w-3xl flex-wrap gap-x-5 gap-y-1" aria-label={t.method.title}>
            {data.items.map((g) => <a key={g.id} href={`#${g.id}`} className="min-h-11 py-2 underline underline-offset-4">{g.title_vi}</a>)}
          </nav>
          {data.items.map((g) => (
            <section key={g.id} id={g.id} className="scroll-mt-8 border-t border-rule pb-8">
              <H2>{g.title_vi}</H2>
              <GuideView g={g} />
            </section>
          ))}
        </>
      )}
    </div>
  );
}
