'use client';

/* The way into the map: a paper map with one flower per neighbourhood, its name and how many plans it has, placed
 * relative to each other. Drawn, so no map tiles load for it. Tapping opens the real map. */

import Link from 'next/link';
import { useTranslation } from 'react-i18next';

import { Medal } from '@/components/Print';
import type { Card } from '@/lib/api';
import { artOf, dyeVars, planSeed } from '@/lib/art';
import { planEmoji } from '@/lib/circle-emoji';

export default function MapTeaser({ cards }: { cards: Card[] }) {
  const { t } = useTranslation();
  const at = cards.filter((c) => c.lat !== null && c.lng !== null && c.status !== 'cancelled');
  if (at.length === 0) return null;
  const places = new Map<string, Card[]>();
  at.forEach((c) => places.set(c.location_label, [...(places.get(c.location_label) ?? []), c]));
  const list = [...places.entries()].sort((a, b) => b[1].length - a[1].length).slice(0, 4);
  // Left to right as they lie on the real map; height alternates so names never meet.
  list.sort((a, b) => (a[1][0].lng as number) - (b[1][0].lng as number));
  return (
    <Link href="/discover?mode=map" className="mpt">
      <svg className="mpt__map" viewBox="0 0 400 210" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
        <path className="mpt__lake" d="M250 -10C262 28 306 34 312 66C318 96 276 104 252 90C222 74 236 20 250 -10Z M40 130C70 120 98 138 90 162C82 184 44 184 32 166C22 150 26 136 40 130Z" />
        <g className="mpt__road" fill="none" strokeLinecap="round"><path strokeWidth="9" d="M-10 96C70 88 128 120 200 116S330 150 410 128M150 -10C160 60 176 90 172 140S186 200 184 230" />
          <path strokeWidth="4" d="M-10 40L120 58L230 20M60 -10L74 230M-10 196L140 174L260 190L410 176M330 -10L322 120L350 230M200 116L262 196M172 60L330 74" />
          <path strokeWidth="1.8" d="M20 -10L36 90M96 -10L104 110M-10 70L160 82M-10 124L172 150M210 -10L204 116M280 110L290 230M380 -10L372 230M322 40L410 48" /></g>
      </svg>
      <span className="mpt__spots">
        {list.map(([name, cs], i) => (
          <span key={name} className="mpt__spot" style={{ ...dyeVars(artOf(planSeed(cs[0])).dye), '--i': i } as React.CSSProperties}>
            <Medal emoji={planEmoji(cs[0].title, cs[0].intent_category)} /><b>{name}</b><small>{t('calendar.plans', { count: cs.length })}</small>
          </span>
        ))}
      </span>
      <span className="mpt__go">{t('homeMore.exploreMap')} <span aria-hidden="true">→</span></span>
    </Link>
  );
}
