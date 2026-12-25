'use client';

/* A Join button that celebrates: it fills with a small spring and a ring of small colour dots flies out when the join
 * goes through. The caller does the real work in `onJoin`; if it fails, the button goes back to Join.
 * Reduced motion: no burst, no spring. */

import { useEffect, useRef, useState } from 'react';

const BITS = [[34, -34], [-40, -22], [52, 4], [-50, 10], [8, -44], [-16, 32], [26, 30]];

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
      timer.current = setTimeout(() => setBurst(false), 1300);
    }
  };

  return (
    <span className={`jbx${wide ? ' jbx--wide' : ''}`}>
      <button type="button" className={`jbx__b${done ? ' jbx__b--on' : ''}`} aria-pressed={done} disabled={busy} onClick={tap}>
        {done ? `✓ ${doneLabel}` : label}
      </button>
      {burst && BITS.map(([x, y], i) => <span key={i} className="jbx__bit" aria-hidden="true" style={{ '--dx': `${x}px`, '--dy': `${y}px` } as React.CSSProperties} />)}
    </span>
  );
}
