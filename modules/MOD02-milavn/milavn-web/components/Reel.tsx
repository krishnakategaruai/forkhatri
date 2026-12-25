'use client';

/* The host's short video in place of the poster. It plays, muted, only while it is on screen, once (nothing loops);
 * a tap on the speaker gives it sound, a tap when it has ended plays it again. With reduced motion it waits to be asked. */

import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { resolveMediaUrl } from '@/lib/api';

export default function Reel({ src }: { src: string }) {
  const { t } = useTranslation();
  const video = useRef<HTMLVideoElement>(null);
  const [muted, setMuted] = useState(true);
  const [playing, setPlaying] = useState(false);

  useEffect(() => {
    const el = video.current;
    if (!el || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const seen = new IntersectionObserver(([e]) => {
      if (e.intersectionRatio >= 0.6) { if (!el.ended) void el.play().catch(() => undefined); }
      else el.pause();
    }, { threshold: [0, 0.6] });
    seen.observe(el);
    return () => seen.disconnect();
  }, [src]);

  // The buttons sit outside the card's link: a button inside a link would open the page instead.
  const toggle = () => {
    const el = video.current;
    if (!el) return;
    if (!playing) { if (el.ended) el.currentTime = 0; void el.play().catch(() => undefined); return; }
    el.muted = !muted; setMuted(!muted);
  };

  return (
    <>
      <video ref={video} className="reel__v" src={`${resolveMediaUrl(src)}#t=0.1`} muted playsInline preload="metadata" aria-hidden="true"
        onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)} onEnded={() => setPlaying(false)} />
      <button type="button" className="reel__b" onClick={(e) => { e.preventDefault(); e.stopPropagation(); toggle(); }}
        aria-label={t(!playing ? 'intro.play' : muted ? 'intro.soundOn' : 'intro.soundOff')}>
        <svg viewBox="0 0 24 24" aria-hidden="true">
          {!playing ? <path d="M8 5l11 7-11 7z" fill="currentColor" /> : <>
            <path d="M4 9h4l5-4v14l-5-4H4z" fill="currentColor" />
            {muted ? <path d="M16 9l5 6M21 9l-5 6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" /> : <path d="M16 9a4 4 0 010 6M18.5 6.5a8 8 0 010 11" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />}
          </>}
        </svg>
      </button>
    </>
  );
}
