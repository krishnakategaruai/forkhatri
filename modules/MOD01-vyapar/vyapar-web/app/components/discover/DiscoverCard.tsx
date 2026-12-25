"use client";

// WORK is the one thing in Vyapar that comes on a white card (25 Dec 2026; the
// other shapes are described in styles/shapes-2026-12.css). Read top to bottom:
//   what it is, what it pays          a small picture of the work, only when we know it
//   the kind of post and what the poster filled in (shift, openings, when)
//   where
//   who posted it and when            the one thing to do
// An annual figure reads "₹X a month" with the yearly one under it: most people
// compare monthly pay. The whole card is the link.
import { useState } from "react";
import Link from "next/link";
import { CardGrow, growCardAttrs, growName, useCardGrow } from "@/app/components/CardGrow";
import { useTranslation } from "react-i18next";
import { BadgeCheck, MapPin } from "lucide-react";
import type { OpportunityCard } from "@/lib/sdk";
import { formatRupees } from "@/lib/format";
import { useRoutes } from "@/app/host/HostProvider";
import { freshnessLabel, signalLabel } from "@/app/components/opportunity/labels";
import { cardVisual, hasPicture, railCategory, workOf } from "./trades";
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
  const { t, i18n } = useTranslation(["discover", "opportunities", "ranking", "explore", "hiring"]);
  const routes = useRoutes();
  const [why, setWhy] = useState(false);
  const grow = useCardGrow(growName("opp", item.id), slot);
  const hidden = useHiddenPosts();
  const work = workOf(item);
  const scene = hasPicture(work, item.type) ? pictureFor(item.id, sceneFor(work, railCategory, item.type), item.title) : null;
  const title = displayTitle(item.title);
  const kind = t(`hiring:kinds.${item.type}`, { defaultValue: t(`opportunities:type.${item.type}` as "type.employment") });
  const s = item.structured;
  // Only what the poster filled in; two at most, so the line stays one glance long.
  const facts = [
    s?.shift ? t(`explore:card.shift.${s.shift}` as "card.shift.day") : null,
    s?.openings && s.openings > 1 ? t("hiring:preview.openings", { count: s.openings }) : null,
    s?.urgency && s.urgency !== "flexible" ? t(`explore:card.needed.${s.urgency}` as "card.needed.today") : null,
    s?.duration ? t(`hiring:options.duration.${s.duration}`) : null,
    item.work_mode === "remote" ? t("explore:card.fromHome") : null,
  ].filter(Boolean).slice(0, 2);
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
    <Link href={routes.opportunity(item.id)} transitionTypes={["vy-forward"]} className="vy-card vy-ocard vy-job" onClick={grow.claim} {...growCardAttrs(grow.name, slot)}>
      {item.sponsored && <span className="vy-badge vy-badge-sponsored">{t("explore:card.sponsored")}</span>}
      <div className="vy-job-head">
        <div>
          <h3 className="vy-ocard-title">{title}</h3>
          {pay && (
            <p className="vy-ocard-pay">
              <span>{pay.monthly ? t("explore:card.perMonth", { amount: pay.main }) : pay.main}</span>
              {pay.yearlyLakh && <small>{t("explore:card.lakhAYear", { range: pay.yearlyLakh })}</small>}
            </p>
          )}
        </div>
        {scene && <span className={`vy-job-pic vy-artband vy-trade-${cardVisual(work, item.type).family}`}><Scene name={scene} /></span>}
      </div>

      <p className="vy-job-facts"><b>{kind}</b>{facts.map((f) => <span key={f}>{f}</span>)}</p>

      {place && (
        <p className="vy-ocard-line">
          <MapPin size={15} strokeWidth={2} aria-hidden="true" />
          {placeName && <span className="vy-ocard-place">{placeName}</span>}
          {placeKm && <span className="vy-ocard-km">{placeName ? `, ${placeKm}` : placeKm}</span>}
        </p>
      )}

      {badge && (
        <p className="vy-ocard-trust" title={badge.description ?? undefined}>
          <BadgeCheck size={16} strokeWidth={2} aria-hidden="true" />
          {badge.label}
        </p>
      )}

      <div className="vy-job-foot">
        <span className="vy-job-by" title={postedFull || undefined}>
          {item.submitter_name && <b>{item.submitter_name}</b>}
          {posted && <span>{posted}</span>}
        </span>
        <span className="vy-job-go">{t(`opportunities:actionLabel.${item.type_action_label}`)}</span>
        <CardMenu postId={item.id} title={title} whyOpen={why} onWhy={reasons.length > 0 ? () => setWhy((v) => !v) : undefined} />
      </div>
      {why && <p className="vy-ocard-reason">{reasons.join(", ")}</p>}
    </Link>
    </CardGrow>
  );
}
