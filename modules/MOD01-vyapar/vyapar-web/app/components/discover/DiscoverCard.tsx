"use client";

// [Design language 2026-09-29, §10] The opportunity card.
//
// FE2's reading order is kept (owner review, 2026-09-29: never an accent
// title, never a run-on meta line, never raw pay, sentence case), and the
// card gains what makes it read in a glance at any literacy level:
//   ▣ trade icon tile (tinted by family — the same icon as the trade rail)
//   title (ink, 2 lines)                              action chip ›
//   PAY — the hero line, always ₹ with its period; an annual "LPA" figure
//         is shown as "₹X a month" with the yearly figure secondary
//         (critique W3: most people compare monthly pay)
//   ⌖ place · distance
//   ── ✓ ONE trust badge (the strongest earned) ·········· posted time
// "Why this?" (FE2) is an info button in the footer that shows the reason
// in place. The whole card is the link; the action chip names what
// happens next. Hover lifts 2px; press springs (language-2026 / discover
// CSS); reduced motion keeps only colour changes.
import { useState } from "react";
import Link from "next/link";
import { CardGrow, growCardAttrs, growName, useCardGrow } from "@/app/components/CardGrow";
import { useTranslation } from "react-i18next";
import { BadgeCheck, ChevronRight, MapPin, Clock } from "lucide-react";
import type { OpportunityCard } from "@/lib/sdk";
import { formatRupees } from "@/lib/format";
import { useRoutes } from "@/app/host/HostProvider";
import { freshnessLabel, signalLabel } from "@/app/components/opportunity/labels";
import { cardVisual, railCategory } from "./trades";
import Scene, { pictureFor, sceneFor } from "@/app/components/art/Scene";
import CardMenu from "@/app/components/reco/CardMenu";
import { useHiddenPosts } from "@/app/components/reco/feedbackStore";

/** "CHAT CHEF NEEDED" → "Chat chef needed"; any mixed-case title is left as written. */
// Only letters that have a case count: Hindi, Telugu, Kannada and Marathi
// have none, so "दुकान के लिए GST अकाउंटेंट" must not read as a shouted
// title and come out as "gst" (break-ui sweep 2026-12-22). A title that is
// mostly an Indian script is always left as written.
export function displayTitle(title: string): string {
  const letters = title.replace(/[^\p{L}]/gu, "");
  const cased = title.replace(/[^\p{Lu}\p{Ll}]/gu, "");
  if (cased.length < 4 || cased.length * 2 < letters.length || cased !== cased.toUpperCase()) return title;
  const lower = title.toLowerCase();
  return lower.charAt(0).toUpperCase() + lower.slice(1);
}

/** Past a month, "108 days ago" is arithmetic for the reader: "3 months ago",
 *  "last year", in the member's language (break-ui sweep 2026-12-22). */
function longAgo(days: number, lang: string): string {
  const rtf = new Intl.RelativeTimeFormat(lang, { numeric: "auto" });
  return days < 365 ? rtf.format(-Math.floor(days / 30), "month") : rtf.format(-Math.floor(days / 365), "year");
}

function km(d: number): string {
  return d < 10 ? d.toFixed(1) : String(Math.round(d));
}

/**
 * "₹8–10 LPA" → { monthly: "₹66,700–₹83,300", yearlyLakh: "₹8–10" }.
 * Anything that is not a lakh-per-annum figure is returned as written.
 * The caller words the yearly line ("₹8–10 lakh a year") through a
 * translation key: the recruiter shorthand "LPA" never reaches the screen
 * (owner, 2026-09-30), and the wording follows the reader's language.
 */
export function payLines(
  label: string,
  language: string,
): { main: string; monthly: boolean; yearlyLakh: string | null; /** same as yearlyLakh (restored callers) */ lakhRange: string | null } {
  // [2026-09-30, glossary] one wording for a monthly figure everywhere:
  // "₹12,000 a month". A poster's "₹12,000 / month", "per month", "/mo",
  // "pm" all become the bare amount, worded by the caller's key.
  const perMonth = label.match(/^(.*?₹.*?)\s*(?:\/\s*(?:month|mo)|per\s+month|a\s+month|p\.?m\.?)\s*$/i);
  if (perMonth) return { main: perMonth[1].trim(), monthly: true, yearlyLakh: null, lakhRange: null };
  const m = label.match(/₹\s?([\d.]+)\s?(?:[–-]\s?₹?\s?([\d.]+))?\s?(?:LPA|lpa|lakh(?:s)? (?:per|a) (?:annum|year))/);
  if (!m) return { main: label, monthly: false, yearlyLakh: null, lakhRange: null };
  // A converted figure is an estimate: round it to ₹1,000 ("₹1,17,000", not "₹1,16,700").
  const month = (lakh: string) => Math.round((parseFloat(lakh) * 100000) / 12 / 1000) * 1000 * 100; // paise
  const lo = formatRupees(month(m[1]), language);
  const main = m[2] ? `${lo}–${formatRupees(month(m[2]), language)}` : lo;
  const range = m[2] ? `₹${m[1]}–${m[2]}` : `₹${m[1]}`;
  return { main, monthly: true, yearlyLakh: range, lakhRange: range };
}

const TRUST_ORDER = ["verified_business", "verified_professional", "verified", "id_verified", "top_rated", "rising"];

export default function DiscoverCard({ item, slot = "list" }: { item: OpportunityCard; /** Which row/list this card sits in (see CardGrow). */ slot?: string }) {
  const { t, i18n } = useTranslation(["discover", "opportunities", "ranking", "explore"]);
  const routes = useRoutes();
  const [why, setWhy] = useState(false);
  const grow = useCardGrow(growName("opp", item.id), slot);
  const hidden = useHiddenPosts();
  const visual = cardVisual(item.required_capabilities, item.type);
  const scene = pictureFor(item.id, sceneFor(item.required_capabilities, railCategory, item.type), item.title);
  const rawPay = item.compensation_label || item.compensation;
  const pay = rawPay ? payLines(rawPay, i18n.language) : null;
  // Server labels first ("Madhapur · In your area"), else the older fields.
  // Two parts, so a long locality shortens and the distance never does
  // (break-ui: "Secunderabad Cantonment, 2.6 km a…" hid the number).
  const placeName = item.location_label ?? item.location;
  const placeKm = item.distance_label ?? (item.distance_km != null ? t("discover:businesses.distanceAway", { km: km(item.distance_km) }) : null);
  const place = placeName || placeKm;
  const postedFull = freshnessLabel(t, item.posted_days_ago);
  // The clock icon already says "posted": the footer reads "23 days ago".
  const days = item.posted_days_ago;
  const posted =
    days === null || days === undefined
      ? ""
      : days === 0
        ? t("explore:card.agoToday")
        : days === 1
          ? t("explore:card.agoYesterday")
          : days < 30
            ? t("explore:card.agoDays", { days })
            : longAgo(days, i18n.language);
  const badge = [...(item.poster_badges ?? [])].sort(
    (a, b) => (TRUST_ORDER.indexOf(a.key) + 99) % 99 - ((TRUST_ORDER.indexOf(b.key) + 99) % 99),
  )[0];
  const reasons = [
    item.relevance_reason ? signalLabel(t, item.relevance_reason, "") : "",
    item.source_segment === "community" ? t("explore:card.fromCommunity") : t("explore:card.publicSource"),
  ].filter(Boolean);

  // [Recommendations] a post the member said "Not interested" to leaves every list at once.
  if (hidden.has(item.id)) return null;

  return (
    <CardGrow name={grow.name}>
    <Link href={routes.opportunity(item.id)} transitionTypes={["vy-forward"]} className="vy-card vy-ocard" onClick={grow.claim} {...growCardAttrs(grow.name, slot)}>
      <div className={`vy-ocard-top vy-artband vy-trade-${visual.family}`}>
        <Scene name={scene} />
        <span className="vy-ocard-tags">
          {item.sponsored && <span className="vy-badge vy-badge-sponsored">{t("explore:card.sponsored")}</span>}
          <span className="vy-ocard-action">
            {t(`opportunities:actionLabel.${item.type_action_label}`)}
            <ChevronRight size={15} strokeWidth={2.25} aria-hidden="true" />
          </span>
        </span>
      </div>

      <h3 className="vy-ocard-title">{displayTitle(item.title)}</h3>

      {pay && (
        <p className="vy-ocard-pay">
          <span>{pay.monthly ? t("explore:card.perMonth", { amount: pay.main }) : pay.main}</span>
          {pay.yearlyLakh && <small>{t("explore:card.lakhAYear", { range: pay.yearlyLakh })}</small>}
        </p>
      )}

      {place && (
        <p className="vy-ocard-line">
          <MapPin size={15} strokeWidth={2} aria-hidden="true" />
          {placeName && <span className="vy-ocard-place">{placeName}</span>}
          {placeKm && <span className="vy-ocard-km">{placeName ? `, ${placeKm}` : placeKm}</span>}
        </p>
      )}

      <div className="vy-ocard-foot">
        {badge ? (
          <span className="vy-ocard-trust" title={badge.description ?? undefined}>
            <BadgeCheck size={16} strokeWidth={2} aria-hidden="true" />
            {badge.label}
          </span>
        ) : (
          <span />
        )}
        <span className="vy-ocard-when" title={postedFull || undefined}>
          {posted && (
            <>
              <Clock size={14} strokeWidth={2} aria-hidden="true" />
              {posted}
            </>
          )}
          <CardMenu postId={item.id} title={displayTitle(item.title)} whyOpen={why} onWhy={reasons.length > 0 ? () => setWhy((v) => !v) : undefined} />
        </span>
      </div>
      {why && <p className="vy-ocard-reason">{reasons.join(", ")}</p>}
    </Link>
    </CardGrow>
  );
}
