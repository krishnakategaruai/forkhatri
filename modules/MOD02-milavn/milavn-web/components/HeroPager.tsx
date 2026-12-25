'use client';

/* The first thing on Home: one photograph, the whole screen. The plans that come next wait in a film strip; tap one
 * and its picture opens out of the strip until it fills the screen. Swiping works too. The words stay few: what,
 * when, who, and one button. Nothing moves by itself. */

import Link from 'next/link';
import { useRef, ViewTransition, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';

import Deck from '@/components/Deck';
import EventPoster from '@/components/EventPoster';
import Photo from '@/components/Photo';
import type { Card } from '@/lib/api';
import { formatInr } from '@/lib/format';
import { artFor, isStock } from '@/lib/posterArt';

export type Slide = { card: Card; label: string | null; when: string; who: string; action?: ReactNode };

export default function HeroPager({ slides, label }: { slides: Slide[]; label: string }) {
  const { t, i18n } = useTranslation();
  const root = useRef<HTMLElement>(null);
  const opening = useRef(false);

  const open = (i: number, thumb: HTMLElement) => {
    const box = root.current;
    const row = box?.querySelector<HTMLElement>('.deck__row');
    const go = () => row?.scrollTo({ left: i * row.clientWidth, behavior: 'instant' }); // every page is as wide as the row
    const pic = box?.querySelectorAll<HTMLElement>('.opn__pic')[i];
    if (!box || !pic || opening.current) return;
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) { go(); return; }
    opening.current = true;
    const b = box.getBoundingClientRect(); const r = thumb.getBoundingClientRect();
    const full = pic.cloneNode(true) as HTMLElement;
    full.className = 'opn__pic opn__pic--opening';
    full.setAttribute('aria-hidden', 'true'); full.removeAttribute('href');
    full.querySelector('img')?.setAttribute('loading', 'eager');
    box.appendChild(full);
    const run = full.animate(
      [{ clipPath: `inset(${r.top - b.top}px ${b.right - r.right}px ${b.bottom - r.bottom}px ${r.left - b.left}px round 8px)` }, { clipPath: 'inset(0px 0px 0px 0px round 0px)' }],
      { duration: 760, easing: 'cubic-bezier(0.7, 0, 0.15, 1)', fill: 'forwards' },
    );
    const done = () => { go(); requestAnimationFrame(() => requestAnimationFrame(() => { full.remove(); opening.current = false; })); };
    run.finished.then(done, done);
  };

  return (
    <section className="opn" aria-label={label} ref={root}>
      <Deck label={label} className="deck--hero" nav={(at) => (
        <div className="flm">
          {slides.map(({ card }, i) => (
            <button key={card.id} type="button" className="flm__b" aria-label={card.title} aria-current={i === at || undefined} style={{ order: (i - at + slides.length) % slides.length }} onClick={(e) => { if (i !== at) open(i, e.currentTarget.querySelector<HTMLElement>('.flm__pic') ?? e.currentTarget); }}>
              <span className="flm__pic"><Photo src={card.cover_image_url} sizes="160px" eager /></span>
              <span className="flm__t">{card.title}</span>
            </button>
          ))}
        </div>
      )}>
        {slides.map(({ card, label: tag, when, who, action }, i) => (
          <article key={card.id} className="opn__pg" data-face={artFor(card).face} data-own={!isStock(card.cover_image_url) || undefined}>
            <Link href={`/a/${card.slug}`} className="opn__pic" aria-label={card.title}>
              {!isStock(card.cover_image_url) ? <EventPoster card={card} eager={i < 2} /> : i === 0 ? <ViewTransition name={`cover-${card.slug}`} share="mv-morph" default="none"><Photo src={card.cover_image_url} sizes="100vw" eager /></ViewTransition> : <Photo src={card.cover_image_url} sizes="100vw" eager={i === 1} />}
            </Link>
            <div className="opn__txt">
              {tag && <span className="opn__tag">{tag}</span>}
              <Link href={`/a/${card.slug}`} className="opn__title">{card.title}</Link>
              <span className="opn__line">{when}<br />{card.location_label}</span>
              <span className="opn__act">{action ?? <Link href={`/a/${card.slug}`} className="opn__btn">{card.price_paise != null && !card.viewer_status && card.spots_left !== 0 ? `${t('book.book')} ${formatInr(card.price_paise, i18n.language)}` : t('poster.open')}</Link>}<span key={who} className="opn__who">{who}</span></span>
            </div>
          </article>
        ))}
      </Deck>
    </section>
  );
}
