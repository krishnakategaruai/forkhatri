"use client";
// The welcome story (owner, 24 Dec 2026: "a person walking on street of shops to
// find job"). Someone with a bag walks past the bazaar's shops, stops at the one
// with a work board, the board gets its tick, and the scene lifts to show the app.
//
// - First open on this device only, about four seconds, over the app while it
//   loads. A tap or a key skips it at once (lib/welcome.ts does both, and starts
//   it before the first paint; this only holds the picture).
// - Reduced motion: the last picture, still, for the same reading time.
// - Hidden from screen readers and never focusable; the app is under it.
// If a re-render replaces the picture midway it carries on from the time already
// shown instead of starting again.
import { useLayoutEffect, useRef } from "react";
import { useTranslation } from "react-i18next";
import { Shops } from "@/app/components/art/Street";
import Walker from "@/app/components/art/Walker";

/** Where each swag of the toran starts: enough of them for a very wide screen. */
const SWAGS = Array.from({ length: 34 }, (_, i) => (i - 15) * 100);

export default function WelcomeStreet() {
  const { t } = useTranslation("common");
  const ref = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    const at = (window as unknown as { __vyWelcomeAt?: number }).__vyWelcomeAt;
    if (at !== undefined) ref.current?.style.setProperty("--wl-shown", `-${Math.round(performance.now() - at)}ms`);
  }, []);
  return (
    <div ref={ref} id="vy-welcome" className="vy-wl" aria-hidden="true" suppressHydrationWarning>
      <span className="wl-sun" />
      <svg className="wl-birds" viewBox="0 0 60 24" fill="none" stroke="var(--art-ink)" strokeWidth="1.8" strokeLinecap="round"><path d="M4 12q5-6 8 0 4-6 8 0M30 6q4-5 7 0 3-5 7 0M38 18q4-5 7 0 3-5 7 0" /></svg>
      {/* The marigold toran over a shop's door. */}
      <svg className="wl-toran" viewBox="0 0 400 90" preserveAspectRatio="xMidYMin meet" fill="none" stroke="var(--art-ink)" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
        <g>
          {SWAGS.map((x) => <path key={x} d={`M${x} 6q50 44 100 0`} stroke="var(--art-marigold)" strokeWidth="10" strokeDasharray="0.1 9" />)}
          {SWAGS.map((x) => (
            <g key={x}><path d={`M${x} 6v44`} stroke="var(--art-brick)" strokeWidth="10" strokeDasharray="0.1 9" /><path d={`M${x} 52q-11 12 0 26 11-14 0-26z`} fill="var(--art-leaf)" /></g>
          ))}
        </g>
      </svg>
      <div className="wl-words">
        <b>{t("app.name")}</b>
        <span className="wl-line wl-line1">{t("welcome.line1")}</span>
        <span className="wl-line wl-line2">{t("welcome.line2")}</span>
      </div>
      <div className="wl-ground">
        <svg className="wl-shops" viewBox="0 0 900 150" fill="none" stroke="var(--art-ink)" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
          <Shops />
          {/* the street goes on, for a wide screen */}
          <g transform="translate(886 0)"><Shops /></g>
          <g className="wl-board">
            <path d="M764 140l5-38h32l5 38M772 140h26" fill="var(--art-paper)" /><rect x="766" y="92" width="38" height="36" rx="3" fill="var(--art-neel)" /><path d="M776 107h18v13h-18zM781 107v-4h8v4" fill="var(--art-marigold)" />
            <g className="wl-tick"><circle cx="804" cy="92" r="10" fill="var(--art-leaf)" /><path d="M799.5 92l3 3.4 6-6.4" stroke="var(--art-paper)" strokeWidth="2.6" /></g>
          </g>
        </svg>
        <div className="wl-hop"><Walker className="wl-walker" /></div>
      </div>
      <span className="wl-skip">{t("welcome.skip")}</span>
    </div>
  );
}
