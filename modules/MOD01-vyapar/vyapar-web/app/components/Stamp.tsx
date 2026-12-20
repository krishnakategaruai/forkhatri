"use client";
// [Neel Ledger 2026-12-20] design-direction-2027.md §7.1, §7.4, §8 "Stamp
// mark". Vyapar's one celebratory symbol: a Neel-deep ring stamp, pressed
// onto the screen when something becomes official — a post goes LIVE, a
// person is HIRED, a profile is VERIFIED, money is PAID. Rare moments only
// (the stamp stops meaning anything if it appears everywhere). It drops,
// presses with the reward spring and blooms ink; on Android it gives one
// 12 ms buzz at the impact. iPhone web has no reliable vibration, so the
// press itself is the feel there. Decorative: the words beside it say what
// happened, so it is hidden from screen readers. Under reduced motion it
// simply appears, with no buzz (CSS in styles/ledger-2026.css).
import { useEffect } from "react";
import { useTranslation } from "react-i18next";

export type StampWord = "live" | "hired" | "verified" | "paid";

export default function Stamp({ word, size = 64, press = true }: { word: StampWord; size?: number; press?: boolean }) {
  const { t } = useTranslation(["common"]);

  useEffect(() => {
    if (!press || typeof navigator === "undefined" || !("vibrate" in navigator)) return;
    if (!/Android/i.test(navigator.userAgent)) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    // The impact lands about 180 ms in (the drop before the squash).
    const id = window.setTimeout(() => navigator.vibrate(12), 180);
    return () => window.clearTimeout(id);
  }, [press]);

  return (
    <span className="vy-stamp" data-press={press ? "" : undefined} style={{ ["--stamp-size" as string]: `${size}px` }} aria-hidden="true">
      <span className="vy-stamp-ink" />
      <span className="vy-stamp-word">{t(`common:stamp.${word}`)}</span>
    </span>
  );
}
