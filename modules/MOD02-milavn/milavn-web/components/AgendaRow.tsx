'use client';

/* One line of the week on Home: the time, what it is, where and who, and a small photo.
 * It carries the same facts as ActivityCard (FR006: what / when / where / who / how many / why)
 * in about a quarter of the height, so several events fit on the first phone screen. */

import Link from 'next/link';
import { ViewTransition, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';

import { useLiveStatus } from '@/components/ActivityCard';
import CategoryIcon from '@/components/CategoryIcon';
import { resolveMediaUrl, type Card } from '@/lib/api';
import { formatDayLabel, formatInr, formatTime } from '@/lib/format';

export default function AgendaRow({ card, showDay = false, action, morph = true }: { card: Card; showDay?: boolean; action?: ReactNode; morph?: boolean }) {
  const { t, i18n } = useTranslation();
  const live = useLiveStatus(card.time_start, card.time_end);
  const cancelled = card.status === 'cancelled';
  const status = card.viewer_status && card.viewer_status !== 'cancelled' ? card.viewer_status : null;
  const cover = resolveMediaUrl(card.cover_image_url);
  const spots = card.capacity !== null && card.spots_left !== null ? (card.spots_left > 0 ? t('card.spotsLeft', { count: card.spots_left }) : t('card.full')) : null;
  const facts = [
    card.going_count === 0 ? t('card.beFirst') : t('card.going', { count: card.going_count }),
    spots,
    card.price_paise != null ? formatInr(card.price_paise, i18n.language) : null,
  ].filter(Boolean).join(' · ');
  const row = (
    <Link href={`/a/${card.slug}`} className={`ag${cancelled ? ' ag--off' : ''}`}>
      <span className="ag__time">
        {live.state === 'live' && !cancelled ? <b className="ag__now">{t('card.now')}</b> : <b>{formatTime(card.time_start, i18n.language)}</b>}
        {showDay && <small>{formatDayLabel(card.time_start, i18n.language)}</small>}
        {live.state === 'soon' && !cancelled && <small>{t('card.startsIn', { minutes: live.minutes })}</small>}
      </span>
      <span className="ag__body">
        <b className="ag__title">{card.title}</b>
        <span className="ag__line">{card.location_label}{card.distance_label ? ` · ${card.distance_label}` : ''}</span>
        <span className="ag__line">{card.host_name} · {facts}</span>
        {cancelled ? <span className="ag__tag ag__tag--off">{t('card.cancelled')}</span>
          : status ? <span className="ag__tag">✓ {t(`card.youAre.${status}`)}</span>
            : card.why_reason ? <span className="ag__line ag__why">{card.why_reason}</span> : null}
      </span>
      <span className="ag__pic" data-cat={card.intent_category}>
        {cover ? (morph ? <ViewTransition name={`cover-${card.slug}`} share="mv-morph" default="none"><img src={cover} alt="" loading="lazy" /></ViewTransition> : <img src={cover} alt="" loading="lazy" />) : <CategoryIcon category={card.intent_category} size={28} animated />}
      </span>
    </Link>
  );
  // A quick action (Home's Join) sits under the row, outside the link, so a tap on it never opens the page.
  return action ? <div className="ag-wrap">{row}<div className="ag-act">{action}</div></div> : row;
}
