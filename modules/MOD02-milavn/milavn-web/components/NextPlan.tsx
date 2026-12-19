'use client';

/* The large photo at the top of Home: the member's next plan, or, with no plan yet, the best event near them
 * (the server's own ranking, with its reason as the label, FR008). */

import Link from 'next/link';
import { ViewTransition } from 'react';
import { useTranslation } from 'react-i18next';

import { useLiveStatus } from '@/components/ActivityCard';
import CategoryIcon from '@/components/CategoryIcon';
import { resolveMediaUrl, type Card } from '@/lib/api';
import { formatInr, formatWhen } from '@/lib/format';

export default function NextPlan({ card, label, morph = true }: { card: Card; label: string; morph?: boolean }) {
  const { t, i18n } = useTranslation();
  const live = useLiveStatus(card.time_start, card.time_end);
  const cover = resolveMediaUrl(card.cover_image_url);
  const when = live.state === 'live' ? t('home.happeningNow') : `${formatWhen(card.time_start, i18n.language)}${live.state === 'soon' ? ` · ${t('card.startsIn', { minutes: live.minutes })}` : ''}`;
  const facts = [
    card.location_label,
    card.going_count > 0 ? t('card.going', { count: card.going_count }) : t('card.beFirst'),
    card.price_paise != null ? formatInr(card.price_paise, i18n.language) : null,
  ].filter(Boolean).join(' · ');
  return (
    <Link href={`/a/${card.slug}`} className="np" data-cat={card.intent_category}>
      {cover ? (morph ? <ViewTransition name={`cover-${card.slug}`} share="mv-morph" default="none"><img className="np__img" src={cover} alt="" /></ViewTransition> : <img className="np__img" src={cover} alt="" />) : <span className="np__emo"><CategoryIcon category={card.intent_category} size={72} animated /></span>}
      {label && <span className="np__tag">{label}</span>}
      <span className="np__body">
        <b className="np__title">{card.title}</b>
        <span>{when}</span>
        <span className="np__sub">{facts}</span>
      </span>
    </Link>
  );
}
