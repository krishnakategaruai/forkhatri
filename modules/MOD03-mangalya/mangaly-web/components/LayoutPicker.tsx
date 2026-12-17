"use client";

/**
 * Cards-per-row picker for the Discover wall, shown top right: Auto (fits the screen), 1, 2 or 4
 * across. The choice is kept on this device. The wall reads it from `data-cols` (see globals.css).
 */
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

export type WallColumns = "auto" | "1" | "2" | "4";
const CHOICES: WallColumns[] = ["auto", "1", "2", "4"];
const KEY = "mangaly:wall-columns";

export function useWallColumns(): [WallColumns, (c: WallColumns) => void] {
  const [cols, setCols] = useState<WallColumns>("auto");
  useEffect(() => {
    try {
      const saved = localStorage.getItem(KEY) as WallColumns | null;
      if (saved && CHOICES.includes(saved)) setCols(saved);
    } catch {
      /* storage blocked: keep Auto */
    }
  }, []);
  const choose = (c: WallColumns) => {
    setCols(c);
    try {
      localStorage.setItem(KEY, c);
    } catch {
      /* keep for this visit only */
    }
  };
  return [cols, choose];
}

function Glyph({ n }: { n: WallColumns }) {
  const count = n === "auto" ? 0 : Number(n);
  if (!count) {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    );
  }
  const gap = 2;
  const w = (16 - gap * (count - 1)) / count;
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      {Array.from({ length: count }, (_, i) => (
        <rect key={i} x={4 + i * (w + gap)} y={5} width={w} height={14} rx={1.5} fill="currentColor" />
      ))}
    </svg>
  );
}

export default function LayoutPicker({ value, onChange }: { value: WallColumns; onChange: (c: WallColumns) => void }) {
  const { t } = useTranslation("discover");
  return (
    <div className="layoutpick" role="group" aria-label={t("layout.label")}>
      {CHOICES.map((c) => {
        const label = c === "auto" ? t("layout.auto") : t("layout.n", { count: Number(c) });
        return (
          <button
            key={c}
            type="button"
            className={`layoutpick__btn${value === c ? " is-on" : ""}`}
            aria-pressed={value === c}
            aria-label={label}
            title={label}
            onClick={() => onChange(c)}
          >
            <Glyph n={c} />
          </button>
        );
      })}
    </div>
  );
}
