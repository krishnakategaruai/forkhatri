"use client";

/**
 * Test or Live, on the first screen (owner, 26 Dec 2026).
 *
 * They are two separate sites with two separate databases, so test people can never
 * appear among real members. A site is Test unless it was built with FK_SITE=live.
 * FK_OTHER_SITE_URL is the address of the other one; until Live has one, choosing it
 * says that it is not open yet.
 */
import { useState } from "react";
import type { Translate } from "@/lib/i18n";

export const SITE: "test" | "live" = process.env.NEXT_PUBLIC_FK_SITE === "live" ? "live" : "test";
const OTHER = /^https:\/\//.test(process.env.NEXT_PUBLIC_FK_OTHER_SITE_URL ?? "") ? process.env.NEXT_PUBLIC_FK_OTHER_SITE_URL! : null;

export default function SiteSwitch({ t }: { t: Translate }) {
  const [closed, setClosed] = useState(false);
  return (
    <div className="site-switch">
      <div className="segmented" role="radiogroup" aria-label={t("siteLabel")}>
        {(["test", "live"] as const).map((site) => (
          <button
            key={site}
            type="button"
            role="radio"
            aria-checked={site === SITE}
            className="segment"
            onClick={() => {
              if (site === SITE) setClosed(false);
              else if (OTHER) window.location.assign(OTHER);
              else setClosed(true);
            }}
          >
            {t(site === "test" ? "siteTest" : "siteLive")}
          </button>
        ))}
      </div>
      <p role="status">{t(closed ? "siteNotOpen" : SITE === "test" ? "siteTestNote" : "siteLiveNote")}</p>
    </div>
  );
}
