'use client';

/* A plan in a row: its poster, and under it when, what, where, the price and one button in the poster's own colour. */

import Link from 'next/link';
import { useState, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';

import { useLiveStatus } from '@/components/ActivityCard';
import CardAction, { CardPrice } from '@/components/CardAction';
import EventPoster from '@/components/EventPoster';
import Reel from '@/components/Reel';
import type { Card } from '@/lib/api';
import { inClass, scheduleLine, shortDay } from '@/lib/classes';
import { formatWhen } from '@/lib/format';
import { artFor, isStock, toneVars, type Tone } from '@/lib/posterArt';

export default function PlanCard({ card, action, note }: { card: Card; action?: ReactNode; note?: string | null }) {
  const { t, i18n } = useTranslation();
  const live = useLiveStatus(card.time_start, card.time_end);
  const off = card.status === 'cancelled';
  const days = scheduleLine(card, i18n.language, t);
  const [seen] = useState(() => Date.now());
  const [tone, setTone] = useState<Tone | null>(null);
  return (
    <article className="pcd" data-off={off || undefined} style={toneVars(isStock(card.cover_image_url) ? artFor(card).tone : tone)}>
      {card.intro?.video && <span className="pcd__pic reel"><Link href={`/a/${card.slug}`} tabIndex={-1} aria-hidden="true" className="reel__go" /><Reel src={card.intro.video} /></span>}
      <Link href={`/a/${card.slug}`} className="pcd__link">
        {!card.intro?.video && <span className="pcd__pic"><EventPoster card={card} sizes="(min-width: 900px) 340px, 82vw" onTone={setTone} /></span>}
        <span className="pcd__when" data-live={(!days && live.state === 'live') || undefined}>{off ? t('card.cancelled') : days ? note ?? (inClass(card.schedule!, seen) ? t('classes.inClass') : days) : live.state === 'live' && !note ? t('home.happeningNow') : note ?? formatWhen(card.time_start, i18n.language)}</span>
        {card.listed_by && <span className="outtag">{t('outside.label')}</span>}
        <b className="pcd__title">{card.title}</b>
        {days && <span className="pcd__line">{t('classes.countFrom', { count: card.schedule!.classes, date: shortDay(card.time_start, i18n.language) })}</span>}
        <span className="pcd__line">{card.location_label}</span>
        {card.intro?.voice && <span className="pcd__line">{t('intro.hasVoice')}</span>}
      </Link>
      <div className="pcd__foot">
        <CardPrice card={card} />
        {action ?? <CardAction card={card} />}
      </div>
    </article>
  );
}
