'use client';

/* A sideways row of plan cards (owner, 2026-12-19: "can it be a swipe carousel?"): big photo (or the
 * category emoji), title, when, where and who, and an optional action under it (Home's Join). Dots show
 * which card you are on. Swiping on past the last card calls onEdge(+1), back past the first onEdge(-1),
 * so Home can move to the next or previous filter. */

import Link from 'next/link';
import { ViewTransition, useRef, useState, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';

import { useLiveStatus } from '@/components/ActivityCard';
import CategoryIcon from '@/components/CategoryIcon';
import { resolveMediaUrl, type Card } from '@/lib/api';
import { formatInr, formatWhen } from '@/lib/format';

function PlanCard({ card, action }: { card: Card; action?: ReactNode }) {
  const { t, i18n } = useTranslation();
  const live = useLiveStatus(card.time_start, card.time_end);
  const cancelled = card.status === 'cancelled';
  const status = card.viewer_status && card.viewer_status !== 'cancelled' ? card.viewer_status : null;
  const cover = resolveMediaUrl(card.cover_image_url);
  const when = live.state === 'live' && !cancelled ? t('home.happeningNow') : formatWhen(card.time_start, i18n.language);
  const spots = card.capacity !== null && card.spots_left !== null ? (card.spots_left > 0 ? t('card.spotsLeft', { count: card.spots_left }) : t('card.full')) : null;
  const facts = [
    spots,
    card.price_paise != null ? formatInr(card.price_paise, i18n.language) : null,
  ].filter(Boolean).join(' · ');
  return (
    <article className={`pcard${cancelled ? ' pcard--off' : ''}`}>
      <Link href={`/a/${card.slug}`} className="pcard__link">
        <span className="pcard__pic" data-cat={card.intent_category}>
          {cover ? <ViewTransition name={`cover-${card.slug}`} share="mv-morph" default="none"><img src={cover} alt="" loading="lazy" /></ViewTransition> : <CategoryIcon category={card.intent_category} size={52} animated />}
          {live.state === 'live' && !cancelled && <span className="pcard__live"><span className="live-dot" aria-hidden="true" /> {t('card.now')}</span>}
        </span>
        <span className="pcard__body">
          <b className="pcard__title">{card.title}</b>
          <span className="pcard__line">📅 {when}</span>
          <span className="pcard__line">📍 {card.location_label}{card.distance_label ? ` · ${card.distance_label}` : ''}</span>
          {/* The count rolls in again whenever it changes (someone joined). */}
          <span className="pcard__line">{card.listed_by ?? card.host_name} · <span key={card.going_count} className="pcard__count">{card.going_count === 0 ? t('card.beFirst') : t('card.going', { count: card.going_count })}</span>{facts ? ` · ${facts}` : ''}</span>
          {cancelled ? <span className="ag__tag ag__tag--off">{t('card.cancelled')}</span>
            : status ? <span className="ag__tag">✓ {t(`card.youAre.${status}`)}</span>
              : card.why_reason ? <span className="pcard__line ag__why">{card.why_reason}</span> : null}
        </span>
      </Link>
      {action && <div className="pcard__act">{action}</div>}
    </article>
  );
}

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
    const i = Math.max(0, Math.min(cards.length - 1, Math.round(row.scrollLeft / (first.offsetWidth + 12))));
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
