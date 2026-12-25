'use client';

/* "Expos to explore" (owner, 2026-12-19): big fairs where many shops and stalls come together, listed by their
 * organisers and approved by Samaj reviewers (migration 060), on now or within the month. A wide swipeable row
 * further down Home (the top of Home is for highlights). A multi-day expo says which day it is. */

import Link from 'next/link';
import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';

import Print, { Medal } from '@/components/Print';
import { artOf, dyeVars, planSeed } from '@/lib/art';
import { planEmoji } from '@/lib/circle-emoji';
import { api, resolveMediaUrl, type Card } from '@/lib/api';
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
  const [at, setAt] = useState(0);
  const [now] = useState(() => Date.now());
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => { api<Card[]>('/discovery/expos').then(setCards).catch(() => setCards([])); }, []);
  if (!cards || cards.length === 0) return null;

  const onScroll = () => {
    const row = ref.current;
    const first = row?.firstElementChild as HTMLElement | null;
    if (!row || !first) return;
    const i = Math.round(row.scrollLeft / (first.offsetWidth + 12));
    if (i !== at) setAt(Math.max(0, Math.min(cards.length - 1, i)));
  };

  return (
    <section className="mev fade-in" aria-labelledby="expos-title">
      <div className="stack" style={{ gap: 2 }}>
        <h2 id="expos-title" className="hm-h">🎪 {t('expos.title')}</h2>
        <p className="caption" style={{ margin: 0 }}>{t('expos.lead')}</p>
      </div>
      <div className="mev__row" ref={ref} onScroll={onScroll}>
        {cards.map((c) => {
          const cover = resolveMediaUrl(c.cover_image_url);
          const day = dayOf(c, now);
          return (
            <Link key={c.id} href={`/a/${c.slug}`} className="mev__card" data-cat={c.intent_category}>
              {cover ? <img src={cover} alt="" /> : <span className="poster__print" style={dyeVars(artOf(planSeed(c)).dye)}><Print seed={planSeed(c)} /><Medal emoji={planEmoji(c.title, c.intent_category)} /></span>}
              <span className="mev__tag">{day ? t('mainEvents.dayOf', { n: day.n, total: day.total }) : t('expos.on')}</span>
              <span className="mev__body">
                <b className="mev__title">{c.title}</b>
                <span>{formatWhen(c.time_start, i18n.language)}{c.time_end ? ` – ${formatWhen(c.time_end, i18n.language)}` : ''}</span>
                <span className="mev__sub">{[c.location_label, c.listed_by ? t('outside.listedBy', { name: c.listed_by }) : null].filter(Boolean).join(' · ')}</span>
              </span>
            </Link>
          );
        })}
      </div>
      {cards.length > 1 && <div className="hrail__dots" aria-hidden="true">{cards.map((c, i) => <i key={c.id} className={i === at ? 'on' : ''} />)}</div>}
    </section>
  );
}
