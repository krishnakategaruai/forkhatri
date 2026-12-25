'use client';

/* The first thing on Home: one photograph, the whole screen wide. Swipe for the next plan; the picture drifts a
 * little slower than the page (Deck sets --o). The words stay few: what, when, who, and one button. */

import Link from 'next/link';
import { ViewTransition, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';

import Deck from '@/components/Deck';
import Photo from '@/components/Photo';
import type { Card } from '@/lib/api';
import { formatInr } from '@/lib/format';

export type Slide = { card: Card; label: string | null; when: string; who: string; action?: ReactNode };

export default function HeroPager({ slides, label }: { slides: Slide[]; label: string }) {
  const { t, i18n } = useTranslation();
  return (
    <section className="opn" aria-label={label}>
      <Deck label={label} className="deck--hero">
        {slides.map(({ card, label: tag, when, who, action }, i) => (
          <article key={card.id} className="opn__pg">
            <Link href={`/a/${card.slug}`} className="opn__pic" aria-label={card.title}>
              {i === 0 ? <ViewTransition name={`cover-${card.slug}`} share="mv-morph" default="none"><Photo src={card.cover_image_url} sizes="100vw" eager /></ViewTransition> : <Photo src={card.cover_image_url} sizes="100vw" eager={i === 1} />}
            </Link>
            <div className="opn__txt">
              {tag && <span className="opn__tag">{tag}</span>}
              <Link href={`/a/${card.slug}`} className="opn__title">{card.title}</Link>
              <span className="opn__line">{when}<br />{card.location_label}{card.price_paise != null ? `, ${formatInr(card.price_paise, i18n.language)}` : ''}</span>
              <span className="opn__act">{action ?? <Link href={`/a/${card.slug}`} className="opn__btn">{t('poster.open')}</Link>}<span key={who} className="opn__who">{who}</span></span>
            </div>
          </article>
        ))}
      </Deck>
    </section>
  );
}
