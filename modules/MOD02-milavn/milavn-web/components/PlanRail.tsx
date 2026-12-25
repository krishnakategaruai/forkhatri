'use client';

/* A sideways row of plan cards (owner, 2026-12-19: "can it be a swipe carousel?"): each a photograph
 * with its words underneath (PlanCard.tsx) and an optional action (Home's Join). Dots show
 * which card you are on. Swiping on past the last card calls onEdge(+1), back past the first onEdge(-1),
 * so Home can move to the next or previous filter. */

import { useRef, useState, type ReactNode } from 'react';

import PlanCard from '@/components/PlanCard';
import type { Card } from '@/lib/api';

export default function PlanRail({ cards, action, onEdge }: {
  cards: Card[]; action?: (c: Card) => ReactNode; onEdge?: (step: 1 | -1) => void;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const [at, setAt] = useState(0);
  const start = useRef<{ x: number; y: number; atStart: boolean; atEnd: boolean } | null>(null);

  const onScroll = () => {
    const row = ref.current;
    const first = row?.firstElementChild as HTMLElement | null;
    if (!row || !first) return;
    const i = Math.max(0, Math.min(cards.length - 1, Math.round(row.scrollLeft / (first.offsetWidth + 16))));
    if (i !== at) setAt(i);
  };
  // Touch and mouse both: a touch pan that scrolls the row cancels its pointer events, so touches are read from touch events.
  const point = (e: React.TouchEvent | React.PointerEvent) => ('changedTouches' in e ? e.changedTouches[0] : e);
  const down = (e: React.TouchEvent | React.PointerEvent) => {
    const row = ref.current;
    if (!row) return;
    const p = point(e);
    start.current = { x: p.clientX, y: p.clientY, atStart: row.scrollLeft <= 2, atEnd: row.scrollLeft >= row.scrollWidth - row.clientWidth - 2 };
  };
  const up = (e: React.TouchEvent | React.PointerEvent) => {
    const s = start.current;
    start.current = null;
    if (!s || !onEdge) return;
    const p = point(e);
    const dx = p.clientX - s.x;
    const dy = p.clientY - s.y;
    if (Math.abs(dx) < 50 || Math.abs(dx) < Math.abs(dy) * 1.5) return;
    if (dx < 0 && s.atEnd) onEdge(1);
    if (dx > 0 && s.atStart) onEdge(-1);
  };

  return (
    <div className="prail">
      <div className="prail__row" ref={ref} onScroll={onScroll} onTouchStart={down} onTouchEnd={up} onPointerDown={(e) => { if (e.pointerType === 'mouse') down(e); }} onPointerUp={(e) => { if (e.pointerType === 'mouse') up(e); }}>
        {cards.map((c) => <PlanCard key={c.id} card={c} action={action?.(c)} />)}
      </div>
      {cards.length > 1 && (
        <div className="hrail__dots" aria-hidden="true">
          {cards.map((c, i) => <i key={c.id} className={i === at ? 'on' : ''} />)}
        </div>
      )}
    </div>
  );
}
