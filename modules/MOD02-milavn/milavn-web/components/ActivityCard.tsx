'use client';

/* The six-question card (FR006): what, when, where, who, how many and why, led by the event's poster. The price and
 * one button in the poster's own colour sit under it. Real time, on the device: live while the event is on, and
 * "in 40 min" when it is close. The why-reason is grounded in a real ranking factor (FR008). */

import Link from 'next/link';
import { useEffect, useState, ViewTransition } from 'react';
import { useTranslation } from 'react-i18next';

import CardAction, { CardPrice } from '@/components/CardAction';
import EventPoster from '@/components/EventPoster';
import Reel from '@/components/Reel';
import type { Card } from '@/lib/api';
import { inClass, scheduleLine, shortDay } from '@/lib/classes';
import { formatWhen } from '@/lib/format';
import { artFor, isStock, toneVars, type Tone } from '@/lib/posterArt';

const DEFAULT_DURATION_MS = 2 * 60 * 60 * 1000;

export function TrustPill({ level, label, positive, onMedia }: { level: string; label: string; positive: boolean; onMedia?: boolean }) {
  const cls = onMedia ? (positive ? 'pill pill--onmedia' : 'pill pill--onmedia-neutral') : positive ? 'pill pill--trust' : 'pill pill--neutral';
  return (
    <span className={cls} data-level={level}>
      {positive && <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" aria-hidden="true"><path d="M5 12l5 5L19 7" /></svg>}
      {label}
    </span>
  );
}

/** Live status computed on the device and refreshed every minute: 'live' | 'soon' (≤ 90 min) | null. */
export function useLiveStatus(start: string, end: string | null): { state: 'live' | 'soon' | null; minutes: number } {
  const compute = () => {
    const now = Date.now(); const s = new Date(start).getTime(); const e = end ? new Date(end).getTime() : s + DEFAULT_DURATION_MS;
    if (now >= s && now <= e) return { state: 'live' as const, minutes: 0 };
    const mins = Math.round((s - now) / 60000);
    if (mins > 0 && mins <= 90) return { state: 'soon' as const, minutes: mins };
    return { state: null, minutes: 0 };
  };
  const [st, setSt] = useState(compute);
  useEffect(() => { setSt(compute()); const id = setInterval(() => setSt(compute()), 60000); return () => clearInterval(id); }, [start, end]); // eslint-disable-line react-hooks/exhaustive-deps
  return st;
}

export default function ActivityCard({ card, compact = false }: { card: Card; compact?: boolean }) {
  const { t, i18n } = useTranslation();
  const when = formatWhen(card.time_start, i18n.language);
  const live = useLiveStatus(card.time_start, card.time_end);
  const label = `${card.listed_by ? `${t('outside.label')}, ` : ''}${card.title}, ${scheduleLine(card, i18n.language, t) ?? when}, ${card.location_label}${card.distance_label ? `, ${card.distance_label}` : ''}, ${t('card.hostedBy')} ${card.host_name}, ${t('card.going', { count: card.going_count })}, ${card.why_reason}`;
  const cancelled = card.status === 'cancelled';
  const [tone, setTone] = useState<Tone | null>(null);
  const days = scheduleLine(card, i18n.language, t);
  const [seen] = useState(() => Date.now());
  const now = cancelled ? t('card.cancelled') : days ? (inClass(card.schedule!, seen) ? t('classes.inClass') : days) : live.state === 'live' ? t('card.now') : live.state === 'soon' ? t('card.startsIn', { minutes: live.minutes }) : when;
  return (
    <article className={`acd${compact ? ' acd--compact' : ''}`} data-off={cancelled || undefined} style={toneVars(isStock(card.cover_image_url) ? artFor(card).tone : tone)}>
      {card.intro?.video && <span className="acd__pic reel"><Link href={`/a/${card.slug}`} tabIndex={-1} aria-hidden="true" className="reel__go" /><Reel src={card.intro.video} /></span>}
      <Link href={`/a/${card.slug}`} className="acd__link" aria-label={label}>
        {!card.intro?.video && <span className="acd__pic"><ViewTransition name={`cover-${card.slug}`} share="mv-morph" default="none"><EventPoster card={card} sizes="(min-width: 900px) 340px, 80vw" onTone={setTone} /></ViewTransition></span>}
        <span className="acd__body">
          <span className="pcd__when" data-live={(!days && live.state === 'live') || undefined}>{now}</span>
          {card.listed_by && <span className="outtag">{t('outside.label')}</span>}
          <h3 className="acd__title">{card.title}</h3>
          {days && <span className="pcd__line">{t('classes.countFrom', { count: card.schedule!.classes, date: shortDay(card.time_start, i18n.language) })}</span>}
          <span className="pcd__line">{card.location_label}{card.distance_label ? `, ${card.distance_label}` : ''}</span>
          {card.intro?.voice && <span className="pcd__line">{t('intro.hasVoice')}</span>}
          {!compact && <span className="acd__host"><span className="pcd__line">{t('card.hostedBy')} {card.listed_by ?? card.host_name}</span><TrustPill level={card.trust_level} label={card.trust_label} positive={card.trust_positive} /></span>}
        </span>
      </Link>
      <div className="acd__foot"><CardPrice card={card} /><CardAction card={card} /></div>
    </article>
  );
}
