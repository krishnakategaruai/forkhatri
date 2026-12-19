'use client';

/* Google's animated versions of the emoji Milavn already uses (Noto Animated Emoji, CC BY 4.0; credit in
 * public/anim/CREDITS.txt). The files are bundled in public/anim/<codepoint>.json, so nothing is fetched
 * from Google at run time. The small Lottie player loads only when one of these is on screen.
 *
 * Plays once when it scrolls into view (or loops, for empty screens). Until the player is ready, and always
 * with Reduce motion on or for an emoji without an animation, the plain emoji shows. */

import { useEffect, useRef, useState } from 'react';

import { withBasePath } from '@/lib/base-path';

// The emoji that have an animation in public/anim (codepoint file names).
const ANIMATED: Record<string, string> = {
  '🏸': '1f3f8', '☕': '2615', '📚': '1f4da', '🎉': '1f389', '🤝': '1f91d', '🙏': '1f64f', '✨': '2728', '👋': '1f44b', '🔔': '1f514',
};

export function hasAnimation(emoji: string): boolean {
  return emoji in ANIMATED;
}

type Player = { destroy: () => void; play: () => void; goToAndPlay: (v: number, f?: boolean) => void };

export default function AnimatedEmoji({ emoji, size = 48, loop = false, playKey }: { emoji: string; size?: number; loop?: boolean; playKey?: unknown }) {
  const box = useRef<HTMLSpanElement>(null);
  const player = useRef<Player | null>(null);
  const [ready, setReady] = useState(false);
  const code = ANIMATED[emoji];

  useEffect(() => {
    const el = box.current;
    if (!code || !el) return;
    if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) return;
    let cancelled = false;
    const start = async () => {
      const lottie = (await import('lottie-web/build/player/lottie_light')).default;
      if (cancelled || !box.current) return;
      const anim = lottie.loadAnimation({
        container: box.current, renderer: 'svg', loop, autoplay: true, path: withBasePath(`/anim/${code}.json`),
        rendererSettings: { preserveAspectRatio: 'xMidYMid meet' },
      });
      anim.addEventListener('DOMLoaded', () => { if (!cancelled) setReady(true); });
      player.current = anim as unknown as Player;
    };
    // Start only when it is (nearly) on screen: no work for emoji the person never scrolls to.
    const io = new IntersectionObserver((entries) => {
      if (entries.some((e) => e.isIntersecting)) { io.disconnect(); void start(); }
    }, { rootMargin: '120px' });
    io.observe(el);
    return () => { cancelled = true; io.disconnect(); player.current?.destroy(); player.current = null; };
  }, [code, loop]);

  // A new playKey (a tap, a join) plays it again from the start.
  useEffect(() => { if (playKey !== undefined) player.current?.goToAndPlay(0, true); }, [playKey]);

  return (
    <span className={`aemo${ready ? ' aemo--ready' : ''}`} style={{ width: size, height: size, fontSize: Math.round(size * 0.82) }} aria-hidden="true">
      <span ref={box} className="aemo__anim" />
      <span className="aemo__still">{emoji}</span>
    </span>
  );
}
