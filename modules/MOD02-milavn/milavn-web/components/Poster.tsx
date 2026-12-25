'use client';

/* A plan as a designed poster: its cloth, a window with the photo (or the plan's emoji on a sun of petals), the
 * date as a paper stamp and the title set large. An organiser's own picture is shown whole, framed by the cloth. */

import Link from 'next/link';
import { ViewTransition, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';

import { useLiveStatus } from '@/components/ActivityCard';
import Print, { Medal } from '@/components/Print';
import { resolveMediaUrl, type Card } from '@/lib/api';
import { artOf, dyeVars, planSeed } from '@/lib/art';
import { planEmoji } from '@/lib/circle-emoji';
import { formatInr, formatTime, intlLocale } from '@/lib/format';

export default function Poster({ card, label, action, big = false, morph = false }: { card: Card; label?: string | null; action?: ReactNode; big?: boolean; morph?: boolean }) {
  const { t, i18n } = useTranslation();
  const live = useLiveStatus(card.time_start, card.time_end);
  const seed = planSeed(card);
  const art = artOf(seed);
  const photo = resolveMediaUrl(card.cover_image_url);
  const own = !!card.cover_image_url && !card.cover_image_url.startsWith('/assets/');
  const shape = own ? 'frame' : ['arch', 'round'][(art.n >>> 9) % 2];
  const d = new Date(card.time_start);
  const part = (o: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat(intlLocale(i18n.language), { timeZone: 'Asia/Kolkata', ...o }).format(d);
  const cancelled = card.status === 'cancelled';
  const status = card.viewer_status && card.viewer_status !== 'cancelled' ? card.viewer_status : null;
  const note = cancelled ? t('card.cancelled') : live.state === 'live' ? t('card.now') : live.state === 'soon' ? t('card.startsIn', { minutes: live.minutes }) : label ?? (status ? `✓ ${t(`card.youAre.${status}`)}` : null);
  const img = photo && <img src={photo} alt="" loading={big ? 'eager' : 'lazy'} />;
  return (
    <article className={`pst${big ? ' pst--big' : ''}${cancelled ? ' pst--off' : ''}`} data-shape={shape} style={dyeVars(art.dye)}>
      <Link href={`/a/${card.slug}`} className="pst__link">
        <span className="pst__art">
          <Print seed={seed} scale={big ? 1 : 0.8} />
          {img ? <span className="pst__win">{morph ? <ViewTransition name={`cover-${card.slug}`} share="mv-morph" default="none">{img}</ViewTransition> : img}</span> : <Medal emoji={planEmoji(card.title, card.intent_category)} />}
          <span className="pst__date"><small>{part({ weekday: 'short' })}</small><b>{part({ day: 'numeric' })}</b><small>{part({ month: 'short' })}</small></span>
          {note && <span className="pst__note" data-live={live.state === 'live' || undefined}>{note}</span>}
        </span>
        <span className="pst__txt">
          <b className="pst__title">{card.title}</b>
          <span className="pst__line">{formatTime(card.time_start, i18n.language)} · {card.location_label}{card.distance_label ? ` · ${card.distance_label}` : ''}</span>
        </span>
      </Link>
      <div className="pst__foot">
        <span className="pst__facts"><b>{card.price_paise != null ? formatInr(card.price_paise, i18n.language) : t('evp.free')}</b><span key={card.going_count} className="pcard__count">{card.going_count > 0 ? t('card.going', { count: card.going_count }) : t('card.beFirst')}</span></span>
        {action ?? <Link href={`/a/${card.slug}`} className="pst__open">{t('poster.open')} →</Link>}
      </div>
    </article>
  );
}
