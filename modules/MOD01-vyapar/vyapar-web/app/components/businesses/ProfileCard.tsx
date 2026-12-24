"use client";

// [Design language 2026-09-29, §10] A business / professional profile in
// the same card language as a Discover opportunity:
//   ▣ trade tile (the profile's first skill, else its category)   View ›
//   NAME (ink, 2 lines; morphs into the listing page's title)
//   what they do (skills, 2 lines)
//   ⌖ locality · distance
//   reputation, short form on one line ("3 of 3 recommend" / "New on
//   Vyapar"); the full detail stays on the profile page
//   ── ✓ ONE trust signal for the profile KIND (glossary): a business shows
//   "Business verified"; a person's work profile shows the badge the API
//   gives it ("Verified business owner", a credential …)
// No relevance reason on profiles ("posted by someone verified" is an
// opportunity phrase; distance is already on the card). The viewer's own
// profile is labelled "Your profile" (the list puts it last).
// Replaces LivingCard on the directory (LivingCard stays for its other uses).
// [2026-09-30] An <article> with a stretched title link, so the two actions
// can be real buttons: "Ask for a price" when the owner takes enquiries,
// "Call" when the owner shares a number with this viewer. Never on your own.
import Link from "next/link";
import { useTranslation } from "react-i18next";
import { BadgeCheck, ChevronRight, MapPin, MessageSquareText, Phone, Star } from "lucide-react";
import type { SearchResult } from "@/lib/sdk";
import { useRoutes } from "@/app/host/HostProvider";
import { Morph } from "@/app/components/Screen";
import { CardGrow, growCardAttrs, growName, useCardGrow } from "@/app/components/CardGrow";
import { cardVisual, categoryVisual, railCategory } from "@/app/components/discover/trades";
import Face from "@/app/components/Face";
import Scene, { pictureFor, sceneFor } from "@/app/components/art/Scene";
// [Trust pack] profession rules, council registrations, paid on time
import { photoBlocked, restrictedProfession } from "@/app/components/trust/Profession";
import { PaidOnTimeLine } from "@/app/components/trust/PaidOnTime";

const TRUST_ORDER = ["verified_business", "verified_professional", "verified", "id_verified", "top_rated", "rising"];

export default function ProfileCard({ result, sponsored = false }: { result: SearchResult; sponsored?: boolean }) {
  const { t } = useTranslation(["discover", "explore", "reviews", "listings"]);
  const routes = useRoutes();
  const l = result.listing;
  const growSlot = sponsored ? "sponsored" : "list";
  const grow = useCardGrow(growName("biz", l.id), growSlot);
  const fromSkills = cardVisual(l.capabilities, "");
  const visual = l.capabilities.length ? fromSkills : categoryVisual(l.categories[0]);
  const scene = pictureFor(l.id, sceneFor(l.capabilities.length ? l.capabilities : l.categories, railCategory, l.kind));
  // [24 Dec 2026] a member's own photo leads the card; the work stands beside it.
  const photo = !photoBlocked(l.profession) && l.photo_url ? l.photo_url : null;
  const what = (l.capability_labels.length ? l.capability_labels : l.category_labels).join(", ");
  const place = [
    l.locality,
    result.distance_label ?? (result.distance_km != null ? t("discover:businesses.distanceAway", { km: result.distance_km }) : null),
  ]
    .filter(Boolean)
    .join(" · ");
  const own = !!l.is_owner;
  // [Trust pack §4] advocates and architects: no reviews, badges, prices or
  // Sponsored; the action is the neutral "Contact". [§5] a council entry
  // that has really been checked is the card's trust line.
  const profession = restrictedProfession(l.profession);
  const council = (l.council_badges ?? []).find((b) => b.status === "verified") ?? null;
  const badge = [...(l.badges ?? [])].sort((a, b) => ((TRUST_ORDER.indexOf(a.key) + 99) % 99) - ((TRUST_ORDER.indexOf(b.key) + 99) % 99))[0];
  const trust = council
    ? council.label
    : l.kind === "business" && (l.verification_state === "verified" || badge?.key === "verified_business")
      ? t("discover:businesses.verifiedLabel")
      : profession
        ? null
        : (badge?.label ?? null);
  const canAsk = !own && l.enquiry_pref === "enabled";
  // [V-2, 2026-12-09] Someone who said they are looking for work is invited to
  // apply; they are not asked for a price. (intent_state only arrives when the
  // person chose to show it.)
  const seeking = !own && !profession && l.intent_visible && (l.intent_state === "looking" || l.intent_state === "open");
  const canCall = !own && !!l.primary_phone;
  const rep = profession ? null : l.reputation;
  const reputation = !rep
    ? null
    : rep.new_on_vyapar || rep.interactions === 0
      ? t("reviews:newOnVyapar")
      : t("reviews:recommendShort", { m: rep.recommends, n: rep.interactions });

  return (
    <CardGrow name={grow.name}>
    <article className="vy-card vy-ocard vy-pcard" {...growCardAttrs(grow.name, growSlot)}>
      <div className={`vy-ocard-top vy-artband vy-trade-${visual.family}`} data-photo={photo ? "" : undefined}>
        {photo && <Face name={l.name} photo={photo} className="vy-face-lead" />}
        <Scene name={scene} />
        <span className="vy-ocard-tags">
          {sponsored && !profession && <span className="vy-badge vy-badge-sponsored">{t("explore:card.sponsored")}</span>}
          {own && <span className="vy-badge vy-badge-own">{t("explore:biz.yourProfile")}</span>}
          {seeking && (
            <span className="vy-badge vy-badge-verified">
              {l.intent_state === "looking" ? t("listings:detail.intentLooking") : t("listings:detail.intentOpen")}
            </span>
          )}
          <span className="vy-ocard-action" aria-hidden="true">
            <span>{t("explore:biz.viewProfile")}</span>
            <ChevronRight size={15} strokeWidth={2.25} />
          </span>
        </span>
      </div>

      <Morph name={`listing-${l.id}`}>
        <h3 className="vy-ocard-title">
          <Link href={routes.listing(l.id)} transitionTypes={["vy-forward"]} className="vy-pcard-link" onClick={grow.claim}>
            {l.name}
          </Link>
        </h3>
      </Morph>
      {what && <p className="vy-pcard-what">{what}</p>}

      {place && (
        <p className="vy-ocard-line">
          <MapPin size={15} strokeWidth={2} aria-hidden="true" />
          <span>{place}</span>
        </p>
      )}
      {reputation && (
        <p className="vy-ocard-line">
          <Star size={15} strokeWidth={2} aria-hidden="true" />
          <span>{reputation}</span>
        </p>
      )}

      {l.paid_on_time?.shown && (
        <p className="vy-ocard-line">
          <PaidOnTimeLine value={l.paid_on_time} />
        </p>
      )}

      {/* The footer only exists when there is a trust signal to show. */}
      {trust && (
        <div className="vy-ocard-foot">
          <span className="vy-ocard-trust">
            <BadgeCheck size={16} strokeWidth={2} aria-hidden="true" />
            {trust}
          </span>
        </div>
      )}

      {(canAsk || canCall) && (
        <div className="vy-pcard-actions">
          {canAsk && (
            <Link href={seeking ? `${routes.enquireListing(l.id)}&intent=hire` : routes.enquireListing(l.id)} className="vy-btn vy-btn-secondary">
              <MessageSquareText size={18} strokeWidth={2} aria-hidden="true" />
              {profession?.contact_label ?? (seeking ? t("explore:biz.inviteToApply") : t("explore:biz.askPrice"))}
            </Link>
          )}
          {canCall && (
            <a href={`tel:${l.primary_phone}`} className="vy-btn vy-btn-ghost">
              <Phone size={18} strokeWidth={2} aria-hidden="true" />
              {t("explore:biz.call")}
            </a>
          )}
        </div>
      )}
    </article>
    </CardGrow>
  );
}
