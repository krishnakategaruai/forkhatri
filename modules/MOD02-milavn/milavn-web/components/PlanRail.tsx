'use client';

/* A sideways row of plan cards (owner, 2026-12-19: "can it be a swipe carousel?"): each a photograph
 * with its words underneath (PlanCard.tsx) and an optional action (Home's Join). The first is wider, like the
 * lead picture on a magazine page; a mouse gets arrows. Swiping on past the last card calls onEdge(+1), back past the first onEdge(-1),
 * so Home can move to the next or previous filter. */

import { useEffect, useRef, useState, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';

import PlanCard from '@/components/PlanCard';
import type { Card } from '@/lib/api';

export default function PlanRail({ cards, action, onEdge }: {
  cards: Card[]; action?: (c: Card) => ReactNode; onEdge?: (step: 1 | -1) => void;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const { t } = useTranslation();
  const [at, setAt] = useState(0);
  const [end, setEnd] = useState(false);
  const start = useRef<{ x: number; y: number; atStart: boolean; atEnd: boolean } | null>(null);

  const onScroll = () => {
    const row = ref.current;
    const first = row?.firstElementChild as HTMLElement | null;
    if (!row || !first) return;
    const lefts = (Array.from(row.children) as HTMLElement[]).map((el) => Math.abs(el.offsetLeft - first.offsetLeft - row.scrollLeft));
    setAt(lefts.indexOf(Math.min(...lefts)));
    setEnd(row.scrollLeft >= row.scrollWidth - row.clientWidth - 2);
  };
  useEffect(() => { onScroll(); }, [cards.length]);
  const go = (step: 1 | -1) => {
    const row = ref.current; const el = row?.children[at + step] as HTMLElement | undefined;
    if (row && el) row.scrollTo({ left: el.offsetLeft - (row.children[0] as HTMLElement).offsetLeft, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' });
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
      {cards.length > 1 && !(at === 0 && end) && (
        <div className="deck__nav prail__nav">
          <button type="button" onClick={() => go(-1)} disabled={at === 0} aria-label={t('deck.prev')}>‹</button>
          <button type="button" onClick={() => go(1)} disabled={end} aria-label={t('deck.next')}>›</button>
        </div>
      )}
    </div>
  );
}
