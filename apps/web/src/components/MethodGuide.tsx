import type { Guide } from "@/lib/api";
import { vi } from "@/messages/vi";

const t = vi.writing.method;
const label = "mb-1 text-s text-ink-muted";

export function GuideSteps({ g }: { g: Guide }) {
  if (!g.steps_vi?.length) return null;
  return (
    <section>
      <p className={label}>{t.steps}</p>
      <ol className="list-decimal space-y-1 pl-6">{g.steps_vi.map((s) => <li key={s}>{s}</li>)}</ol>
    </section>
  );
}

export function GuideStructure({ g }: { g: Guide }) {
  if (!g.structure?.length) return null;
  return (
    <section>
      <p className={label}>{t.structure}</p>
      <ol className="space-y-2">
        {g.structure.map((s, i) => (
          <li key={s.part} className="border-l-2 border-margin pl-3">
            <p><span className="font-semibold">{i + 1}. {s.part}</span>: {s.how_vi}</p>
            {s.example && <p className="font-en text-ink-muted">{s.example}</p>}
          </li>
        ))}
      </ol>
    </section>
  );
}

export function GuideLanguage({ g }: { g: Guide }) {
  if (!g.language?.length) return null;
  return (
    <section>
      <p className={label}>{t.language}</p>
      <dl className="space-y-2">
        {g.language.map((x) => (
          <div key={x.use_vi}>
            <dt className="font-semibold">{x.use_vi}</dt>
            <dd className="font-en">{x.phrases.join(" · ")}</dd>
            {x.example && <dd className="font-en text-ink-muted">{t.example}: {x.example}</dd>}
          </div>
        ))}
      </dl>
    </section>
  );
}

export function GuideList({ items, title }: { items?: string[]; title: string }) {
  if (!items?.length) return null;
  return (
    <section>
      <p className={label}>{title}</p>
      <ul className="list-disc space-y-1 pl-6">{items.map((s) => <li key={s}>{s}</li>)}</ul>
    </section>
  );
}

/** The whole method for one task kind. */
export function GuideView({ g }: { g: Guide }) {
  return (
    <div className="max-w-[68ch] space-y-5">
      <p>{g.summary_vi}</p>
      <GuideSteps g={g} />
      <GuideStructure g={g} />
      <GuideLanguage g={g} />
      <GuideList items={g.mistakes_vi} title={t.mistakes} />
      <GuideList items={g.tips_vi} title={t.tips} />
    </div>
  );
}

/** A collapsible tip box shown inside a studio step. */
export function StepTip({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <details className="max-w-[68ch] rounded-input border border-rule bg-paper-sunken px-4 py-2" open>
      <summary className="min-h-11 cursor-pointer py-2 font-semibold">{title}</summary>
      <div className="space-y-4 pb-2">{children}</div>
    </details>
  );
}
