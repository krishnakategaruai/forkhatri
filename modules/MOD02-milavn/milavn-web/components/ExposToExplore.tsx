'use client';

/* "Expos to explore" (owner, 2026-12-19): big fairs where many shops and stalls come together, listed by their
 * organisers and approved by Samaj reviewers (migration 060), on now or within the month. A swipeable row of posters
 * further down Home (the top of Home is for highlights). A multi-day expo says which day it is. */

import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

import PlanRail from '@/components/PlanRail';
import { api, type Card } from '@/lib/api';
import { formatWhen } from '@/lib/format';

const DAY = 86_400_000;

function dayOf(c: Card, now: number): { n: number; total: number } | null {
  if (!c.time_end) return null;
  const start = Date.parse(c.time_start);
  const end = Date.parse(c.time_end);
  const total = Math.max(1, Math.ceil((end - start) / DAY));
  if (total < 2 || now < start || now > end) return null;
  return { n: Math.min(total, Math.floor((now - start) / DAY) + 1), total };
}

export default function ExposToExplore() {
  const { t, i18n } = useTranslation();
  const [cards, setCards] = useState<Card[] | null>(null);
  const [now] = useState(() => Date.now());
  useEffect(() => { api<Card[]>('/discovery/expos').then(setCards).catch(() => setCards([])); }, []);
  if (!cards || cards.length === 0) return null;

  const note = (c: Card) => {
    const day = dayOf(c, now);
    return day ? t('mainEvents.dayOf', { n: day.n, total: day.total }) : c.time_end ? `${formatWhen(c.time_start, i18n.language)} – ${formatWhen(c.time_end, i18n.language)}` : null;
  };
  return (
    <section className="mev fade-in" aria-labelledby="expos-title">
      <div className="stack" style={{ gap: 2 }}>
        <h2 id="expos-title" className="hm-h">{t('expos.title')}</h2>
        <p className="caption" style={{ margin: 0 }}>{t('expos.lead')}</p>
      </div>
      <PlanRail cards={cards} note={note} />
    </section>
  );
}
