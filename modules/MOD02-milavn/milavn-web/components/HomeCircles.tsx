'use client';

/* "Your circles" on Home, in the same tile as the Circles tab (cover photo, members' faces, or the
 * circle's letter) instead of initials in rings, with what each circle has coming up: an amber dot when
 * something is on today and "2 coming up" under the name. Counts come from the plans Home already has. */

import Link from 'next/link';
import { useTranslation } from 'react-i18next';

import CircleCover from '@/components/CircleCover';
import type { Circle } from '@/lib/api';
import { circleEmoji } from '@/lib/circle-emoji';

export default function HomeCircles({ circles, coming, today }: {
  circles: Circle[]; coming: Record<string, number>; today: Set<string>;
}) {
  const { t } = useTranslation();
  return (
    <section className="stack cx hcx-sec" style={{ gap: 10 }}>
      <div className="row row--between"><h2 className="hm-h">{t('home.yourCircles')}</h2><Link href="/circles" className="link caption">{t('home.seeAll')} ›</Link></div>
      <div className="cx-rail hcx">
        {circles.map((c) => (
          <Link key={c.id} href={`/circles/${c.id}`} className="cx-tile hcx__tile">
            <span className="hcx__cover">
              <CircleCover variant="tile" name={c.name} coverUrl={c.cover_url} faces={c.faces} emoji={circleEmoji(c)} />
              {today.has(c.id) && <i className="hcx__dot" role="img" aria-label={t('homeMore.circleToday')} />}
            </span>
            <span className="cx-tile__name">{c.name}</span>
            {coming[c.id] ? <span className="hcx__note">📅 {t('homeMore.circleComing', { count: coming[c.id] })}</span> : null}
          </Link>
        ))}
        <Link href="/circles" className="cx-tile hcx__tile"><span className="hcx__add" aria-hidden="true">+</span><span className="cx-tile__name">{t('homeMore.findMore')}</span></Link>
      </div>
    </section>
  );
}
