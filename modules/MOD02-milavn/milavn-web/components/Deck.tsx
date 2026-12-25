'use client';

/* A deck you swipe: the front card is the one you use, the next ones wait behind it (a tap brings one forward). The scroll is the
 * browser's own (snap to centre), so it follows the finger exactly; script only turns the cards. Arrows for a
 * mouse. Reduce motion: a plain row. */

import { Children, useCallback, useEffect, useRef, useState, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';

function rest(r: HTMLElement): number {
  const first = r.children[0] as HTMLElement | undefined;
  return first ? parseFloat(getComputedStyle(r).paddingLeft) + first.offsetWidth / 2 : r.clientWidth / 2;
}

export default function Deck({ children, label, className, onActive, nav }: { children: ReactNode; label: string; className?: string; onActive?: (i: number) => void; nav?: (at: number) => ReactNode }) {
  const { t } = useTranslation();
  const row = useRef<HTMLDivElement>(null);
  const frame = useRef(0);
  const [at, setAt] = useState(0);
  const items = Children.toArray(children);

  const turn = useCallback(() => {
    const r = row.current;
    if (!r) return;
    // Phones rest a card in the middle; wide screens rest it at the left edge, so nothing starts half empty.
    const mid = r.scrollLeft + rest(r);
    let best = 0; let near = Infinity;
    (Array.from(r.children) as HTMLElement[]).forEach((el, i) => {
      const o = (el.offsetLeft + el.offsetWidth / 2 - mid) / Math.max(1, el.offsetWidth);
      const c = Math.max(-1.6, Math.min(5, o));
      el.style.setProperty('--o', c.toFixed(3));
      el.style.setProperty('--ao', Math.abs(c).toFixed(3));
      if (Math.abs(o) < near) { near = Math.abs(o); best = i; }
    });
    (Array.from(r.children) as HTMLElement[]).forEach((el, i) => el.toggleAttribute('data-on', i === best));
    setAt(best);
  }, []);
  useEffect(() => {
    turn();
    const ro = new ResizeObserver(turn);
    if (row.current) ro.observe(row.current);
    return () => { ro.disconnect(); cancelAnimationFrame(frame.current); };
  }, [turn, items.length]);
  useEffect(() => { onActive?.(at); }, [at, onActive]);

  const go = (i: number) => {
    const r = row.current; const el = r?.children[i] as HTMLElement | undefined;
    if (r && el) r.scrollTo({ left: el.offsetLeft + el.offsetWidth / 2 - rest(r), behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' });
  };
  return (
    <div className={`deck${className ? ` ${className}` : ''}`} role="group" aria-label={label}>
      <div className="deck__row" ref={row} onScroll={() => { cancelAnimationFrame(frame.current); frame.current = requestAnimationFrame(turn); }}>
        {items.map((c, i) => <div key={i} className="deck__it" onClickCapture={(e) => { if (i > at) { e.preventDefault(); e.stopPropagation(); go(i); } }} style={{ '--i': i } as React.CSSProperties}>{c}</div>)}
      </div>
      {items.length > 1 && (
        <div className="deck__nav">
          <button type="button" onClick={() => go(at - 1)} disabled={at === 0} aria-label={t('deck.prev')}>‹</button>
          {nav?.(at)}
          <span className="deck__dots" aria-hidden="true">{items.map((_, i) => <i key={i} className={i === at ? 'on' : ''} />)}</span>
          <button type="button" onClick={() => go(at + 1)} disabled={at === items.length - 1} aria-label={t('deck.next')}>›</button>
        </div>
      )}
    </div>
  );
}
