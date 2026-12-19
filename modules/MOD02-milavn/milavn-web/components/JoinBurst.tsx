'use client';

/* A Join button that celebrates: it fills amber with a small spring and throws a few emoji when the join
 * goes through. The caller does the real work in `onJoin`; if it fails, the button goes back to Join.
 * Reduced motion: no burst, no spring. */

import { useEffect, useRef, useState } from 'react';

const BITS = [
  { e: '🎉', x: -34, y: -30 }, { e: '✨', x: 30, y: -34 }, { e: '🪔', x: 44, y: 6 }, { e: '✨', x: -46, y: 8 }, { e: '🙌', x: 4, y: -46 },
];

export default function JoinBurst({ label, doneLabel, done, onJoin, wide = false }: {
  label: string; doneLabel: string; done: boolean; onJoin: () => Promise<boolean>; wide?: boolean;
}) {
  const [busy, setBusy] = useState(false);
  const [burst, setBurst] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  useEffect(() => () => clearTimeout(timer.current), []);

  const tap = async (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (busy || done) return;
    setBusy(true);
    const ok = await onJoin().catch(() => false);
    setBusy(false);
    if (ok && !window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
      setBurst(true);
      clearTimeout(timer.current);
      timer.current = setTimeout(() => setBurst(false), 800);
    }
  };

  return (
    <span className={`jbx${wide ? ' jbx--wide' : ''}`}>
      <button type="button" className={`jbx__b${done ? ' jbx__b--on' : ''}`} aria-pressed={done} disabled={busy} onClick={tap}>
        {done ? `✓ ${doneLabel}` : label}
      </button>
      {burst && BITS.map((b, i) => (
        <span key={i} className="jbx__bit" aria-hidden="true" style={{ '--dx': `${b.x}px`, '--dy': `${b.y}px` } as React.CSSProperties}>{b.e}</span>
      ))}
    </span>
  );
}
