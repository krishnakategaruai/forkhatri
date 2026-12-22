"use client";

// ======================================================================
// [Motion 2026-12-21, KKAI motion §1 "feedback"] Pull to refresh on
// Discover. design-direction-2027.md §7.8: the list follows the finger 1:1,
// past the threshold it resists (rubber band), and a short ledger line under
// the top bar grows with the pull; let go past it and the feed is asked for
// again for real, the line runs while it loads, then everything springs back.
//
// Never hijacks scrolling: it only starts when the page is already at the
// very top and the finger moves DOWN; any other move is left to the browser.
// While Discover is open the page's own overscroll is contained, so Chrome's
// pull-to-reload (which would reload the whole app) does not fire on top of
// this one. Only transform and opacity move. Reduced motion: no travel, the
// line simply shows while it loads. Touch only — a mouse never starts it.
// ======================================================================

import * as React from "react";
import { useTranslation } from "react-i18next";

const THRESHOLD = 72; // px of pull that means "refresh"
const HOLD = 44; // where the list rests while it loads

function rubber(dy: number): number {
  if (dy <= THRESHOLD) return dy;
  // Past the threshold every extra pixel moves less (diminishing).
  return THRESHOLD + Math.sqrt(dy - THRESHOLD) * 4;
}

export default function PullToRefresh({ onRefresh, children }: { onRefresh: () => Promise<unknown>; children: React.ReactNode }) {
  const { t } = useTranslation(["discover"]);
  const body = React.useRef<HTMLDivElement>(null);
  const line = React.useRef<HTMLSpanElement>(null);
  const [state, setState] = React.useState<"idle" | "refreshing" | "done">("idle");
  const refreshRef = React.useRef(onRefresh);
  React.useEffect(() => {
    refreshRef.current = onRefresh;
  }, [onRefresh]);

  React.useEffect(() => {
    const root = document.documentElement;
    root.classList.add("vy-ptr-on");
    const el = body.current;
    const bar = line.current;
    if (!el || !bar) return () => root.classList.remove("vy-ptr-on");
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
    let startY = 0;
    let startX = 0;
    let pull = 0;
    let tracking = false;
    let pulling = false;
    let busy = false;

    const place = (y: number, animate: boolean) => {
      el.style.transition = animate ? "transform var(--dur-spring-sheet) var(--spring-sheet)" : "none";
      el.style.transform = y > 0 && !reduce.matches ? `translate3d(0, ${y}px, 0)` : "";
      const p = Math.min(1, y / THRESHOLD);
      bar.style.transition = animate ? "transform var(--dur-base) var(--ease-out), opacity var(--dur-base) var(--ease-out)" : "none";
      bar.style.transform = `scaleX(${p})`;
      bar.style.opacity = y > 0 ? "1" : "0";
      if (y >= THRESHOLD) bar.dataset.ready = "";
      else delete bar.dataset.ready;
    };

    const onStart = (e: TouchEvent) => {
      if (busy || e.touches.length !== 1 || window.scrollY > 0) return;
      // Not from inside something that scrolls sideways or a sheet/dialog.
      const target = e.target as Element | null;
      if (target?.closest("[role=dialog], .vy-filterbar, .vy-trade-rail, input, textarea, select")) return;
      tracking = true;
      pulling = false;
      startY = e.touches[0].clientY;
      startX = e.touches[0].clientX;
      pull = 0;
    };
    const onMove = (e: TouchEvent) => {
      if (!tracking) return;
      const dy = e.touches[0].clientY - startY;
      const dx = e.touches[0].clientX - startX;
      if (!pulling) {
        // Decide once: a downward, mostly vertical move at the top is a pull;
        // anything else belongs to the browser.
        if (Math.abs(dy) < 6 && Math.abs(dx) < 6) return;
        if (dy <= 0 || Math.abs(dx) > Math.abs(dy) || window.scrollY > 0) {
          tracking = false;
          return;
        }
        pulling = true;
      }
      if (e.cancelable) e.preventDefault();
      pull = rubber(Math.max(0, dy));
      place(pull, false);
    };
    const onEnd = () => {
      if (!tracking) return;
      tracking = false;
      if (!pulling) return;
      pulling = false;
      if (pull < THRESHOLD) {
        place(0, true);
        return;
      }
      busy = true;
      setState("refreshing");
      place(HOLD, true);
      bar.dataset.loading = "";
      const finish = () => {
        delete bar.dataset.loading;
        busy = false;
        setState("done");
        place(0, true);
      };
      // Keep the line visible long enough to be read as "it refreshed".
      const minimum = new Promise((r) => setTimeout(r, 450));
      Promise.allSettled([refreshRef.current(), minimum]).then(finish);
    };

    window.addEventListener("touchstart", onStart, { passive: true });
    window.addEventListener("touchmove", onMove, { passive: false });
    window.addEventListener("touchend", onEnd, { passive: true });
    window.addEventListener("touchcancel", onEnd, { passive: true });
    return () => {
      root.classList.remove("vy-ptr-on");
      window.removeEventListener("touchstart", onStart);
      window.removeEventListener("touchmove", onMove);
      window.removeEventListener("touchend", onEnd);
      window.removeEventListener("touchcancel", onEnd);
    };
  }, []);

  return (
    <>
      <div className="vy-ptr" aria-hidden="true">
        <span ref={line} className="vy-ptr-line" />
      </div>
      <span className="vy-visually-hidden" role="status" aria-live="polite">
        {state === "refreshing" ? t("discover:pull.refreshing") : state === "done" ? t("discover:pull.done") : ""}
      </span>
      <div ref={body} className="vy-ptr-body">
        {children}
      </div>
    </>
  );
}
