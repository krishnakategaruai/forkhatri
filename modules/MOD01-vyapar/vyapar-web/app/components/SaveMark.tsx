"use client";

// [Motion 2026-12-21, KKAI motion §1 "feedback"] The save star. When a person
// saves, the star fills and pops from 0.9 back to 1 (one quick scale, about
// a quarter of a second), so the tap visibly "took". Un-saving simply empties
// it: removing something gets no celebration. Opening a page that is already
// saved shows a filled star with no pop. Reduced motion: the fill only.
import { useEffect, useRef, useState } from "react";
import { Star } from "lucide-react";

export default function SaveMark({ saved, size = 18 }: { saved: boolean; size?: number }) {
  const before = useRef(saved);
  const [pop, setPop] = useState(0);
  useEffect(() => {
    if (saved && !before.current) {
      // A new key replays the pop even on a quick save → unsave → save.
      setPop((n) => n + 1);
    }
    before.current = saved;
  }, [saved]);
  return (
    <span key={pop} className="vy-save-mark" data-on={saved ? "" : undefined} data-pop={pop > 0 && saved ? "" : undefined} aria-hidden="true">
      <Star size={size} strokeWidth={2} fill={saved ? "currentColor" : "none"} />
    </span>
  );
}
