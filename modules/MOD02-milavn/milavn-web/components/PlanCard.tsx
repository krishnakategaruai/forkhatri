'use client';

/* A plan in a row: the photograph, and under it when, what and where. Nothing is printed over the picture. */

import Link from 'next/link';
import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';

import { useLiveStatus } from '@/components/ActivityCard';
import Photo from '@/components/Photo';
import type { Card } from '@/lib/api';
import { formatInr, formatWhen } from '@/lib/format';

export default function PlanCard({ card, action }: { card: Card; action?: ReactNode }) {
  const { t, i18n } = useTranslation();
  const live = useLiveStatus(card.time_start, card.time_end);
  const off = card.status === 'cancelled';
  const status = card.viewer_status && card.viewer_status !== 'cancelled' ? t(`card.youAre.${card.viewer_status}`) : null;
  return (
    <article className="pcd" data-off={off || undefined}>
      <Link href={`/a/${card.slug}`} className="pcd__link">
        <span className="pcd__pic"><Photo src={card.cover_image_url} sizes="(min-width: 900px) 280px, 64vw" /></span>
        <span className="pcd__when" data-live={live.state === 'live' || undefined}>{off ? t('card.cancelled') : live.state === 'live' ? t('home.happeningNow') : formatWhen(card.time_start, i18n.language)}</span>
        <b className="pcd__title">{card.title}</b>
        <span className="pcd__line">{card.location_label}</span>
      </Link>
      <div className="pcd__foot">
        <span className="pcd__line">{card.price_paise != null ? formatInr(card.price_paise, i18n.language) : t('evp.free')}{card.going_count > 0 && <>, <span key={card.going_count} className="pcard__count">{t('card.going', { count: card.going_count })}</span></>}</span>
        {action ?? (status && <span className="pcd__you">✓ {status}</span>)}
      </div>
    </article>
  );
}
