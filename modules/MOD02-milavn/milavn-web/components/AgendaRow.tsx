'use client';

/* One plan as one line: its photo, what, when and where, and the one thing to know about it now
 * (you're going, on now, cancelled, or how many are coming). A quarter of a photo card's height, so a
 * whole week can be read at a glance (Calendar, profiles, a person's page). */

import Link from 'next/link';
import { ViewTransition, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';

import { Glyph } from '@/components/Icons';
import { useLiveStatus } from '@/components/ActivityCard';
import CategoryIcon from '@/components/CategoryIcon';
import Photo from '@/components/Photo';
import { resolveMediaUrl, type Card } from '@/lib/api';
import { formatInr, formatTime, formatWhen } from '@/lib/format';

export default function AgendaRow({ card, showDay = false, past = false, action, morph = true, why = false }: { card: Card; showDay?: boolean; past?: boolean; action?: ReactNode; morph?: boolean; why?: boolean }) {
  const { t, i18n } = useTranslation();
  const live = useLiveStatus(card.time_start, card.time_end);
  const lang = i18n.language;
  const cancelled = card.status === 'cancelled';
  const status = card.viewer_status && card.viewer_status !== 'cancelled' ? card.viewer_status : null;
  const cover = resolveMediaUrl(card.cover_image_url);
  const facts = [
    card.going_count > 0 ? t('card.going', { count: card.going_count }) : t('card.beFirst'),
    card.spots_left !== null && card.capacity !== null ? (card.spots_left > 0 ? t('card.spotsLeft', { count: card.spots_left }) : t('card.full')) : null,
    card.price_paise != null ? formatInr(card.price_paise, lang) : null,
  ].filter(Boolean).join(' · ');
  const row = (
    <Link href={`/a/${card.slug}`} className="ag" data-off={cancelled || past || undefined}>
      <span className="ag__pic" data-cat={card.intent_category}>
        {cover ? (morph ? <ViewTransition name={`cover-${card.slug}`} share="mv-morph" default="none"><Photo src={card.cover_image_url} sizes="96px" /></ViewTransition> : <Photo src={card.cover_image_url} sizes="96px" />) : <CategoryIcon category={card.intent_category} size={28} />}
      </span>
      <span className="ag__body">
        <span className="ag__when">
          {live.state === 'live' && !cancelled ? <b className="ag__now"><span className="live-dot" aria-hidden="true" /> {t('home.happeningNow')}</b> : <b>{showDay ? formatWhen(card.time_start, lang) : formatTime(card.time_start, lang)}</b>}
          {live.state === 'soon' && !cancelled && <span>{t('card.startsIn', { minutes: live.minutes })}</span>}
        </span>
        <b className="ag__title">{card.title}</b>
        <span className="ag__line">{card.location_label}{card.distance_label ? ` · ${card.distance_label}` : ''}</span>
        <span className="ag__line">{card.host_name}{!past && !cancelled ? ` · ${facts}` : ''}</span>
        {why && !status && !past && !cancelled && card.why_reason ? <span className="ag__line ag__why">{card.why_reason}</span> : null}
      </span>
      {cancelled ? <span className="ag__tag" data-tone="off">{t('card.cancelled')}</span>
        : status && !past ? <span className="ag__tag">{status === 'interested' ? <Glyph e="⭐" on /> : '✓'} {t(`card.youAre.${status}`)}</span> : null}
    </Link>
  );
  // A quick action (the map's Join) sits outside the link, so a tap on it never opens the page.
  return action ? <div className="ag-wrap">{row}<div>{action}</div></div> : row;
}
