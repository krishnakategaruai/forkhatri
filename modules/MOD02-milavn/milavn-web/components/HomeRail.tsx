'use client';

/* The top of Home as a swipeable row of big photos: the member's next plan (or the best event near them)
 * first, then a few more coming events that have a photo. Dots under it show where you are; the
 * current dot stretches. One slide: the plain large photo, no dots. */

import { useRef, useState } from 'react';

import NextPlan from '@/components/NextPlan';
import type { Card } from '@/lib/api';

export default function HomeRail({ slides }: { slides: { card: Card; label: string }[] }) {
  const ref = useRef<HTMLDivElement>(null);
  const [at, setAt] = useState(0);
  if (slides.length === 1) return <NextPlan card={slides[0].card} label={slides[0].label} />;

  const onScroll = () => {
    const row = ref.current;
    const first = row?.firstElementChild as HTMLElement | null;
    if (!row || !first) return;
    const step = first.offsetWidth + 12;
    const i = Math.max(0, Math.min(slides.length - 1, Math.round(row.scrollLeft / step)));
    if (i !== at) setAt(i);
  };

  return (
    <div className="hrail">
      <div className="hrail__row" ref={ref} onScroll={onScroll}>
        {/* Only the first photo morphs into its event page: the others also appear in the list below, which owns that morph. */}
        {slides.map((s, i) => (
          <div key={s.card.id} className="hrail__slide"><NextPlan card={s.card} label={s.label} morph={i === 0} /></div>
        ))}
      </div>
      <div className="hrail__dots" aria-hidden="true">
        {slides.map((s, i) => <i key={s.card.id} className={i === at ? 'on' : ''} />)}
      </div>
    </div>
  );
}
