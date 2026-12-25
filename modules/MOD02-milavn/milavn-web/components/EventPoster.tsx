'use client';

/* An event's poster. The organiser's own is shown whole, never cropped, on a soft copy of itself. When they gave a wide
 * photo, or nothing, Milavn makes the poster: the event's name set as large as it goes, its date, and the photograph
 * (lib/posterArt.ts). The words are repeated beside every poster as real text, so the art is hidden from screen readers.
 * On a very small card the art drops its words and keeps the picture. */

import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';

import Photo from '@/components/Photo';
import { resolveMediaUrl, type Card } from '@/lib/api';
import { formatTime, intlLocale } from '@/lib/format';
import { artFor, isStock, toneOf, type Tone } from '@/lib/posterArt';

type PosterCard = Pick<Card, 'id' | 'title' | 'time_start' | 'location_label' | 'cover_image_url' | 'intent_category'>;

export default function EventPoster({ card, sizes, eager = false, onTone }: { card: PosterCard; sizes?: string; eager?: boolean; onTone?: (tone: Tone) => void }) {
  const { i18n } = useTranslation();
  const stock = isStock(card.cover_image_url);
  const url = stock ? null : resolveMediaUrl(card.cover_image_url);
  const [wide, setWide] = useState<number | null>(null); // height for its width: a landscape photo is a photo, not a poster
  const [plain, setPlain] = useState(false); // the server refused a readable copy: show it anyway, without its colour
  const img = useRef<HTMLImageElement>(null);
  const read = (el: HTMLImageElement) => {
    if (!el.naturalWidth) return;
    const high = (el.naturalHeight / el.naturalWidth) * 100;
    setWide(high <= 77 ? high : null);
    const tone = plain ? null : toneOf(el);
    if (tone) onTone?.(tone);
  };
  // A picture that arrived before React did never fires onLoad.
  useEffect(() => { if (img.current?.complete) read(img.current); }, [url]); // eslint-disable-line react-hooks/exhaustive-deps

  const picture = url
    ? <img key={plain ? 'p' : 'c'} ref={img} src={url} alt="" crossOrigin={plain ? undefined : 'anonymous'} loading={eager ? 'eager' : 'lazy'} decoding="async" onLoad={(e) => read(e.currentTarget)} onError={() => setPlain(true)} />
    : <Photo src={card.cover_image_url} sizes={sizes} eager={eager} />;

  if (url && !wide) return <span className="psr psr--own" aria-hidden="true" style={{ '--own': `url("${url}")` } as React.CSSProperties}>{picture}</span>;

  const art = artFor(card, wide ?? undefined);
  const d = new Date(card.time_start);
  const part = (o: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat(intlLocale(i18n.language), { timeZone: 'Asia/Kolkata', ...o }).format(d);
  return (
    <span className={`psr psr--${art.layout}`} data-face={art.face} data-light={art.light} aria-hidden="true" style={{ '--bg': art.bg, '--ink': art.ink, '--fs': `${art.size}cqw`, '--high': `${wide ?? 59}cqw` } as React.CSSProperties}>
      <span className="psr__pic">{picture}</span>
      <span className="psr__top"><span>{d.getTime() ? part({ weekday: 'short', day: 'numeric', month: 'short' }) : ''}</span><span>{d.getTime() ? formatTime(card.time_start, i18n.language) : ''}</span></span>
      <span className="psr__t">{card.title}</span>
      <span className="psr__at">{card.location_label}</span>
    </span>
  );
}
