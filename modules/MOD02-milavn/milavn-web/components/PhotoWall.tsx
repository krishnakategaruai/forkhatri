'use client';

/* Things people do together, as a wall of photographs. Each opens something real: the soonest plan for that activity,
 * else a circle that does it, else "start one"; the line under the picture says which. The two rows drift in opposite
 * directions as the page is scrolled (CSS view-timeline; still where that is not supported or motion is reduced) and
 * each can be swiped. */

import Link from 'next/link';
import { useTranslation } from 'react-i18next';

import Photo from '@/components/Photo';
import type { Card, Circle } from '@/lib/api';
import { circlePhoto } from '@/lib/photos';

const ROWS = [
  ['tennis', 'running', 'trek', 'music', 'golf', 'chess', 'dance', 'coffee'],
  ['riding', 'yoga', 'cooking', 'boating', 'badminton', 'art', 'photowalk', 'swim'],
];

export default function PhotoWall({ plans, circles }: { plans: Card[]; circles: Circle[] }) {
  const { t } = useTranslation();
  const found = (k: string) => {
    const pic = `/assets/covers/kw-${k}.jpg`;
    const plan = plans.find((c) => c.status !== 'cancelled' && circlePhoto({ name: c.title }) === pic);
    if (plan) return { href: `/a/${plan.slug}`, line: plan.title };
    const circle = circles.find((c) => circlePhoto({ name: c.name, topic: c.topic }) === pic);
    return circle ? { href: `/circles/${circle.id}`, line: circle.name } : { href: '/circles?create=1', line: t('wall.start') };
  };
  return (
    <section className="wall" aria-labelledby="wall-title">
      <header><h2 id="wall-title">{t('wall.title')}</h2><p>{t('wall.sub')}</p></header>
      {ROWS.map((row, i) => (
        <div key={i} className="wall__clip">
          <div className="wall__row" data-way={i ? 'back' : 'on'}>
            {row.map((k) => {
              const to = found(k);
              return (
                <Link key={k} href={to.href} className="wall__it">
                  <span className="wall__pic"><Photo src={`/assets/covers/kw-${k}.jpg`} sizes="(min-width: 900px) 420px, 272px" /></span>
                  <span className="wall__t"><b>{t(`wall.${k}`)}</b><small>{to.line}</small></span>
                </Link>
              );
            })}
          </div>
        </div>
      ))}
    </section>
  );
}
