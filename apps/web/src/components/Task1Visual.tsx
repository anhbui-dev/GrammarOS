"use client";

import { useEffect, useRef, useState } from "react";
import type { Visual } from "@/lib/api";
import { vi } from "@/messages/vi";

const t = vi.writing.visual;
const COLORS = ["var(--chart-1)", "var(--chart-2)", "var(--chart-3)", "var(--chart-4)"];
const H = 300;
const M = { l: 44, r: 12, t: 12, b: 32 };
const axisText = { fill: "var(--ink-muted)", fontSize: 13 };

/** Second encoding next to colour, so series stay apart in print and for colour-blind readers. */
function Shape({ i, x, y, s = 5 }: { i: number; x: number; y: number; s?: number }) {
  const p = { fill: COLORS[i % 4], stroke: "var(--paper)", strokeWidth: 2 };
  if (i % 4 === 1) return <rect x={x - s} y={y - s} width={s * 2} height={s * 2} {...p} />;
  if (i % 4 === 2) return <path d={`M${x},${y - s - 1}L${x + s + 1},${y + s}L${x - s - 1},${y + s}Z`} {...p} />;
  if (i % 4 === 3) return <path d={`M${x},${y - s - 1}L${x + s + 1},${y}L${x},${y + s + 1}L${x - s - 1},${y}Z`} {...p} />;
  return <circle cx={x} cy={y} r={s} {...p} />;
}

function Legend({ names }: { names: string[] }) {
  return (
    <ul className="mt-2 flex flex-wrap gap-x-5 gap-y-1 text-s">
      {names.map((n, i) => (
        <li key={n} className="flex items-center gap-2">
          <svg width="14" height="14" aria-hidden="true"><Shape i={i} x={7} y={7} /></svg>
          <span className="font-en">{n}</span>
        </li>
      ))}
    </ul>
  );
}

function niceMax(m: number) {
  const step = [1, 2, 2.5, 5, 10].map((k) => k * 10 ** Math.floor(Math.log10(m / 4))).find((s) => s * 4 >= m)!;
  return { max: step * 4, ticks: [0, 1, 2, 3, 4].map((k) => +(k * step).toFixed(6)) };
}

/** Draws at the container's real pixel width, so text stays 13px on a phone. */
function useWidth() {
  const ref = useRef<HTMLDivElement>(null);
  const [w, setW] = useState(600);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const ro = new ResizeObserver(([e]) => setW(Math.max(280, Math.floor(e.contentRect.width))));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return [ref, w] as const;
}

function XYChart({ v }: { v: Extract<Visual, { type: "line" | "bar" }> }) {
  const [ref, w] = useWidth();
  const { max, ticks } = niceMax(Math.max(...v.series.flatMap((s) => s.values)));
  const pw = w - M.l - M.r, ph = H - M.t - M.b, n = v.categories.length;
  const y = (val: number) => M.t + ph * (1 - val / max);
  const x = (i: number) => (v.type === "line" ? M.l + 12 + ((pw - 24) * i) / Math.max(1, n - 1) : M.l + (pw * (i + 0.5)) / n);
  const groupW = pw / n, barW = Math.min(28, (groupW * 0.7) / v.series.length - 2);
  const unit = v.unit ?? "";
  return (
    <div ref={ref}>
      {v.y_label && <p className="text-s text-ink-muted">{v.y_label}</p>}
      <svg width={w} height={H} role="img" aria-label={t.chartLabel(v.title)} className="block">
        {ticks.map((k) => (
          <g key={k}>
            <line x1={M.l} x2={w - M.r} y1={y(k)} y2={y(k)} stroke="var(--rule)" strokeWidth={1} />
            <text x={M.l - 6} y={y(k) + 4} textAnchor="end" {...axisText}>{k}{unit}</text>
          </g>
        ))}
        {v.categories.map((c, i) => <text key={c} x={x(i)} y={H - 10} textAnchor="middle" {...axisText}>{c}</text>)}
        {v.type === "line"
          ? v.series.map((s, si) => (
            <g key={s.name}>
              <polyline points={s.values.map((val, i) => `${x(i)},${y(val)}`).join(" ")} fill="none" stroke={COLORS[si % 4]} strokeWidth={2} />
              {s.values.map((val, i) => (
                <g key={i}><title>{`${s.name}, ${v.categories[i]}: ${val}${unit}`}</title><Shape i={si} x={x(i)} y={y(val)} /></g>
              ))}
            </g>
          ))
          : v.series.map((s, si) => s.values.map((val, i) => {
            const bx = x(i) - (v.series.length * (barW + 2)) / 2 + si * (barW + 2);
            return (
              <rect key={`${si}-${i}`} x={bx} y={y(val)} width={barW} height={y(0) - y(val)} rx={2} fill={COLORS[si % 4]}>
                <title>{`${s.name}, ${v.categories[i]}: ${val}${unit}`}</title>
              </rect>
            );
          }))}
        <line x1={M.l} x2={w - M.r} y1={y(0)} y2={y(0)} stroke="var(--ink-muted)" strokeWidth={1} />
      </svg>
      <Legend names={v.series.map((s) => s.name)} />
    </div>
  );
}

function Pies({ v }: { v: Extract<Visual, { type: "pie" }> }) {
  const [ref, w] = useWidth();
  const names = v.pies[0].slices.map((s) => s.name);
  const each = Math.min(w / v.pies.length, 320), r = Math.min(100, each / 2 - 36);
  return (
    <div ref={ref}>
      <div className="flex flex-wrap justify-center">
        {v.pies.map((pie) => {
          const total = pie.slices.reduce((a, s) => a + s.value, 0);
          let a0 = -Math.PI / 2;
          const c = r + 34;
          return (
            <figure key={pie.label} className="m-0 text-center">
              <svg width={c * 2} height={c * 2} role="img" aria-label={t.chartLabel(`${v.title}, ${pie.label}`)}>
                {pie.slices.map((s) => {
                  const a1 = a0 + (2 * Math.PI * s.value) / total, mid = (a0 + a1) / 2;
                  const p = (a: number, rr = r) => `${c + rr * Math.cos(a)},${c + rr * Math.sin(a)}`;
                  const d = `M${c},${c}L${p(a0)}A${r},${r} 0 ${a1 - a0 > Math.PI ? 1 : 0} 1 ${p(a1)}Z`;
                  a0 = a1;
                  const [lx, ly] = p(mid, r + 18).split(",").map(Number);
                  return (
                    <g key={s.name}>
                      <path d={d} fill={COLORS[names.indexOf(s.name) % 4]} stroke="var(--paper)" strokeWidth={2}><title>{`${s.name}: ${s.value}%`}</title></path>
                      <text x={lx} y={ly + 4} textAnchor="middle" fill="var(--ink)" fontSize={13}>{s.value}%</text>
                    </g>
                  );
                })}
              </svg>
              <figcaption className="font-en">{pie.label}</figcaption>
            </figure>
          );
        })}
      </div>
      <Legend names={names} />
    </div>
  );
}

function DataTable({ columns, rows }: { columns: (string | number)[]; rows: (string | number)[][] }) {
  return (
    <div className="overflow-x-auto">
      <table className="font-en text-m">
        <thead>
          <tr>{columns.map((c, i) => <th key={i} scope="col" className="border-b border-rule px-3 py-1 text-left font-semibold">{c}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>{r.map((c, j) => j === 0
              ? <th key={j} scope="row" className="border-b border-rule px-3 py-1 text-left font-normal">{c}</th>
              : <td key={j} className="border-b border-rule px-3 py-1 text-right tabular-nums">{c}</td>)}</tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** The figure of a Task 1 prompt: graph, chart, table or process, drawn from the prompt's data. */
export function Task1Visual({ v }: { v: Visual }) {
  let body, table: { columns: (string | number)[]; rows: (string | number)[][] } | null = null;
  if (v.type === "line" || v.type === "bar") {
    body = <XYChart v={v as Extract<Visual, { type: "line" | "bar" }>} />;
    table = { columns: ["", ...v.categories], rows: v.series.map((s) => [s.name, ...s.values.map((x) => `${x}${v.unit ?? ""}`)]) };
  } else if (v.type === "pie") {
    body = <Pies v={v} />;
    table = { columns: ["", ...v.pies.map((p) => p.label)],
      rows: v.pies[0].slices.map((s) => [s.name, ...v.pies.map((p) => `${p.slices.find((x) => x.name === s.name)?.value ?? "–"}%`)]) };
  } else if (v.type === "table") {
    body = <DataTable columns={v.columns} rows={v.rows} />;
  } else if (v.type === "map") {
    // the plan is described in words, one column per year, so it reads on a phone and with a screen reader
    body = (
      <div className="grid gap-4 sm:grid-cols-2">
        {v.panels.map((p) => (
          <div key={p.label} className="rounded-input border border-rule bg-paper-sunken px-3 py-2">
            <p className="font-en font-semibold">{p.label}</p>
            <ul className="list-disc pl-5 font-en">
              {p.features.map((f) => <li key={f}>{f}</li>)}
            </ul>
          </div>
        ))}
      </div>
    );
  } else if (v.type === "process") {
    body = (
      <ol className="flex flex-wrap items-stretch gap-2">
        {v.steps.map((s, i) => (
          <li key={s} className="flex items-center gap-2">
            {i > 0 && <span aria-hidden="true" className="text-ink-muted">→</span>}
            <span className="rounded-input border border-rule bg-paper-sunken px-3 py-2">
              <span className="block text-s text-ink-muted">{t.step(i + 1)}</span>
              <span className="font-en">{s}</span>
            </span>
          </li>
        ))}
      </ol>
    );
  }
  return (
    <figure className="my-4 max-w-3xl border-y border-rule py-4">
      <figcaption className="mb-2 font-en font-semibold">{v.title}</figcaption>
      {body}
      {table && (
        <details className="mt-2">
          <summary className="min-h-11 cursor-pointer py-2 text-ink-muted hover:text-ink">{t.dataTable}</summary>
          <DataTable {...table} />
        </details>
      )}
    </figure>
  );
}
