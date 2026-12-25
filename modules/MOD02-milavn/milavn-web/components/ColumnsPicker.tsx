'use client';
// Cards per row, chosen by the member (owner, 25 Dec 2026: "like Mangalya").
// Auto fits the screen; 1, 2 or 4 across is kept on this device, one choice per
// kind of list. The list reads it from data-cols; cards rearrange themselves by
// their own width (container queries in app/system.css).
import { useSyncExternalStore } from "react";
import { useTranslation } from "react-i18next";

export type Columns = "auto" | "1" | "2" | "4";
const CHOICES: Columns[] = ["auto", "1", "2", "4"];
const memory: Record<string, Columns> = {};
const listeners = new Set<() => void>();

function read(key: string): Columns {
  if (memory[key]) return memory[key];
  let saved: string | null = null;
  try {
    saved = window.localStorage.getItem(key);
  } catch {
    /* storage blocked: Auto, and a new choice lasts for this visit */
  }
  // Classes open two across, so several can be compared at a glance.
  return (memory[key] = CHOICES.find((c) => c === saved) ?? (key.endsWith(".classes") ? "2" : "auto"));
}

export function useColumns(list: "plans" | "circles" | "classes"): [Columns, (c: Columns) => void] {
  const key = `milavn.columns.${list}`;
  const value = useSyncExternalStore(
    (on) => {
      listeners.add(on);
      return () => listeners.delete(on);
    },
    () => read(key),
    () => "auto" as Columns,
  );
  return [
    value,
    (c) => {
      memory[key] = c;
      try {
        window.localStorage.setItem(key, c);
      } catch {
        /* see above */
      }
      listeners.forEach((on) => on());
    },
  ];
}

function Glyph({ n }: { n: Columns }) {
  if (n === "auto")
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    );
  const count = Number(n);
  const w = (16 - 2 * (count - 1)) / count;
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      {Array.from({ length: count }, (_, i) => (
        <rect key={i} x={4 + i * (w + 2)} y={5} width={w} height={14} rx={1.2} fill="currentColor" />
      ))}
    </svg>
  );
}

export default function ColumnsPicker({ list }: { list: "plans" | "circles" | "classes" }) {
  const { t } = useTranslation();
  const [value, choose] = useColumns(list);
  return (
    <div className="cols" data-list={list} role="group" aria-label={t("columns.label")}>
      {CHOICES.map((c) => {
        const label = c === "auto" ? t("columns.auto") : t("columns.n", { n: c });
        return (
          <button key={c} type="button" data-n={c} aria-pressed={value === c} aria-label={label} title={label} onClick={() => choose(c)}>
            <Glyph n={c} />
          </button>
        );
      })}
    </div>
  );
}
