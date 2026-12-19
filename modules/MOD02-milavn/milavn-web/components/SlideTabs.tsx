'use client';

/* A row of choices with one highlight that slides (and resizes) to the chosen one, like the tab bar.
 * Scrolls sideways when the labels are long (Telugu, Hindi) and keeps the chosen one in view. */

import { useLayoutEffect, useRef, useState } from 'react';

export default function SlideTabs<K extends string>({ items, value, onChange, label }: {
  items: { key: K; label: string }[]; value: K; onChange: (k: K) => void; label: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const [pill, setPill] = useState<{ left: number; width: number } | null>(null);
  const index = items.findIndex((i) => i.key === value);
  const labels = items.map((i) => i.label).join('|');

  useLayoutEffect(() => {
    const row = ref.current;
    const el = row?.querySelectorAll<HTMLElement>('.stabs__b')[index];
    if (!row || !el) return;
    setPill({ left: el.offsetLeft, width: el.offsetWidth });
    const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    const target = el.offsetLeft - (row.clientWidth - el.offsetWidth) / 2;
    row.scrollTo({ left: Math.max(0, target), behavior: reduce ? 'auto' : 'smooth' });
  }, [index, labels]);

  return (
    <div className="stabs" role="tablist" aria-label={label} ref={ref}>
      {pill && <span className="stabs__pill" style={{ transform: `translateX(${pill.left}px)`, width: pill.width }} aria-hidden="true" />}
      {items.map((i) => (
        <button key={i.key} type="button" role="tab" className="stabs__b" aria-selected={i.key === value} onClick={() => onChange(i.key)}>{i.label}</button>
      ))}
    </div>
  );
}
