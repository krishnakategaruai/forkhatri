"use client";
// [Neel Ledger 2026-12-20] Welcome Concept A, "Shutter up"
// (docs/research/design-direction-2027.md §6). The owner chose it on
// 20 Dec 2026. The morning shop shutter rolls up and behind it is the real
// first question ("What do you want to do today?"): it says "open for
// business" without a splash screen or a carousel.
//
// Rules it keeps:
// - Very first open on this device only (localStorage), and only on the
//   first-run screen, so a returning member never sees it. The /first-run
//   redirect logic is untouched: this only paints over it.
// - Plays while the screen loads (it sits outside the page's Suspense), and
//   never adds waiting: about 0.8 s in all, then it is gone.
// - A tap anywhere skips it at once.
// - Only clip-path, transform and opacity move. With reduced motion it is
//   a 200 ms fade instead.
// - Decorative: hidden from screen readers. The only words are the app's
//   own name, already translated in common.json.
//
// Showing it before the first paint: on a full page load the tiny inline
// script below switches it on while the HTML is parsed (and lets a tap
// skip it before React hydrates); on a client-side arrival (the home
// screen redirecting here) the layout effect does the same before the
// browser paints. The decision is made once per page load (module scope),
// so React's development double-run cannot cancel or replay it.
import { useLayoutEffect, useRef } from "react";
import { useTranslation } from "react-i18next";

const KEY = "vyapar.welcome.v1";
// Runs while the HTML is parsed (full page load only): decides, records the
// visit, switches the shutter on and makes a tap skip it even before React
// has hydrated.
const BOOT = `try{var w=document.getElementById("vy-welcome");if(!localStorage.getItem("${KEY}")){localStorage.setItem("${KEY}","1");window.__vyWelcome=1;window.__vyWelcomeAt=performance.now();var f=function(){w.removeAttribute("data-on");window.__vyWelcomeSkipped=1};w.setAttribute("data-on","");w.addEventListener("pointerdown",f);w.addEventListener("animationend",function(e){if(e.target===w)f()})}else{window.__vyWelcome=0}}catch(e){}`;

// Once per page load: "play" until it has finished or been skipped, then
// "done" for good, so coming back to this screen never replays it.
let phase: "unknown" | "play" | "done" = "unknown";

function decide(): "play" | "done" {
  const boot = (window as unknown as { __vyWelcome?: number }).__vyWelcome;
  if (boot !== undefined) return boot ? "play" : "done";
  try {
    if (localStorage.getItem(KEY)) return "done";
    localStorage.setItem(KEY, "1");
    return "play";
  } catch {
    return "done";
  }
}

function finish(el: HTMLElement): void {
  el.removeAttribute("data-on");
  phase = "done";
}

export default function WelcomeShutter() {
  const { t } = useTranslation(["common"]);
  const ref = useRef<HTMLDivElement>(null);

  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (phase === "unknown") {
      const next = decide();
      // Full page load: the boot script already started it. If it is no
      // longer showing, it was skipped before React arrived.
      // A member whose language differs from the server's first guess
      // (Hindi, Telugu…) gets a client re-render, which replaces this element:
      // so "skipped" is the boot script's own flag, not a missing attribute,
      // and the new element carries on from where the first one was.
      const w = window as unknown as { __vyWelcome?: number; __vyWelcomeAt?: number; __vyWelcomeSkipped?: number };
      phase = next === "play" && w.__vyWelcome !== undefined && w.__vyWelcomeSkipped ? "done" : next;
      if (phase === "play" && w.__vyWelcomeAt !== undefined && !el.hasAttribute("data-on")) {
        const elapsed = performance.now() - w.__vyWelcomeAt;
        if (elapsed > 900) phase = "done";
        else el.style.setProperty("--vy-welcome-elapsed", `-${Math.round(elapsed)}ms`);
      }
    }
    if (phase !== "play") {
      el.removeAttribute("data-on");
      return;
    }
    el.setAttribute("data-on", "");
    const onEnd = (e: AnimationEvent) => {
      if (e.target === el) finish(el);
    };
    el.addEventListener("animationend", onEnd);
    // Safety net: never leave the shutter down if an animation is skipped.
    const id = window.setTimeout(() => finish(el), 1400);
    return () => {
      el.removeEventListener("animationend", onEnd);
      window.clearTimeout(id);
    };
  }, []);

  return (
    <>
      <div
        id="vy-welcome"
        ref={ref}
        className="vy-welcome"
        aria-hidden="true"
        suppressHydrationWarning
        onPointerDown={(e) => {
          e.preventDefault();
          finish(e.currentTarget);
        }}
      >
        <span className="vy-welcome-word">{t("common:app.name")}</span>
      </div>
      <script dangerouslySetInnerHTML={{ __html: BOOT }} />
    </>
  );
}
