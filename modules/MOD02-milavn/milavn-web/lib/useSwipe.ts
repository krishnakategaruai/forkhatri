'use client';

/* A sideways swipe on an area (Home's list): calls back with +1 for a swipe to the left (next) or -1 for a
 * swipe to the right (previous). Only a clearly sideways move counts, so scrolling up and down is untouched;
 * the area carries `touch-action: pan-y` in CSS so the browser leaves sideways moves to us. */

import { useRef } from 'react';

export function useSwipe(onStep: (step: 1 | -1) => void, minDistance = 50) {
  const start = useRef<{ x: number; y: number } | null>(null);
  return {
    onPointerDown: (e: React.PointerEvent) => { start.current = { x: e.clientX, y: e.clientY }; },
    onPointerCancel: () => { start.current = null; },
    onPointerUp: (e: React.PointerEvent) => {
      const s = start.current;
      start.current = null;
      if (!s) return;
      const dx = e.clientX - s.x;
      const dy = e.clientY - s.y;
      if (Math.abs(dx) >= minDistance && Math.abs(dx) > Math.abs(dy) * 1.5) onStep(dx < 0 ? 1 : -1);
    },
  };
}
