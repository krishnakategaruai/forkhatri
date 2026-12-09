"use client";

/* [Owner, 2026-12-09, FUNCTION-CHALLENGES M-5] A faint mark over every screen: the
 * signed-in person's own name and today's date, tiled across the page. A web
 * page cannot stop a screenshot or a second phone's camera (see ScreenGuard),
 * but a leaked screenshot now shows whose screen it came from, which discourages
 * passing families' photos and details around. It sits under the cover of
 * ScreenGuard, ignores taps, and is invisible to anyone who does nothing wrong.
 * Nothing is sent anywhere: the name is the one the session already carries. */

import { useEffect, useState } from "react";

import { getSession } from "@/lib/auth";

function escapeXml(value: string): string {
  return value.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c] as string);
}

export default function ViewerWatermark() {
  const [image, setImage] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    getSession()
      .then((session) => {
        const name = session?.display_name?.trim();
        if (!alive || !name) return;
        const date = new Date().toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
        const svg =
          `<svg xmlns="http://www.w3.org/2000/svg" width="300" height="190">` +
          `<text x="150" y="95" text-anchor="middle" transform="rotate(-24 150 95)" ` +
          `font-family="sans-serif" font-size="15" fill="#3b2418" fill-opacity="0.075">${escapeXml(name)} · ${escapeXml(date)}</text></svg>`;
        setImage(`url("data:image/svg+xml;utf8,${encodeURIComponent(svg)}")`);
      })
      .catch(() => undefined);
    return () => {
      alive = false;
    };
  }, []);

  if (!image) return null;
  return <div className="viewer-watermark" aria-hidden="true" style={{ backgroundImage: image }} />;
}
