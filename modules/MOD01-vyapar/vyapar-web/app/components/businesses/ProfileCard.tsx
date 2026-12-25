"use client";

// PEOPLE AND BUSINESSES are colour tiles led by a picture (25 Dec 2026,
// styles/shapes-2026-12.css); a white card always means work.
//   name, what they do, where, "3 of 3 recommend", ONE trust line, then the
//   real buttons: "Ask for a price" when they take enquiries, "Call" when they
//   share a number with this viewer. Never on your own.
// The name is a stretched link, so the whole tile opens the profile.
import Link from "next/link";
import { useTranslation } from "react-i18next";
import { BadgeCheck, MapPin, MessageSquareText, Phone, ThumbsUp } from "lucide-react";
import type { SearchResult } from "@/lib/sdk";
import { useRoutes } from "@/app/host/HostProvider";
import { Morph } from "@/app/components/Screen";
import { CardGrow, growCardAttrs, growName, useCardGrow } from "@/app/components/CardGrow";
import Portrait, { toneAt } from "@/app/components/Portrait";
// [Trust pack] profession rules, council registrations, paid on time
import { photoBlocked, restrictedProfession } from "@/app/components/trust/Profession";
import { PaidOnTimeLine } from "@/app/components/trust/PaidOnTime";

const TRUST_ORDER = ["verified_business", "verified_professional", "verified", "id_verified", "top_rated", "rising"];

export default function ProfileCard({ result, sponsored = false, index = 0 }: { result: SearchResult; sponsored?: boolean; /** Place in its list: picks the colour. */ index?: number }) {
  const { t } = useTranslation(["discover", "explore", "reviews", "listings"]);
  const routes = useRoutes();
  const l = result.listing;
  const growSlot = sponsored ? "sponsored" : "list";
  const grow = useCardGrow(growName("biz", l.id), growSlot);
  const photo = !photoBlocked(l.profession) && l.photo_url ? l.photo_url : null;
  const what = (l.capability_labels.length ? l.capability_labels : l.category_labels).join(", ");
  const away = result.distance_label ?? (result.distance_km != null ? t("discover:businesses.distanceAway", { km: result.distance_km }) : null);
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
  const isNew = !rep || rep.new_on_vyapar || rep.interactions === 0;
  const reputation = !rep
    ? null
    : isNew
      ? t("reviews:newOnVyapar")
      : t("reviews:recommendShort", { m: rep.recommends, n: rep.interactions });

  return (
    <CardGrow name={grow.name}>
    <article className="vy-who vy-pcard" data-tone={toneAt(index)} {...growCardAttrs(grow.name, growSlot)}>
      <Portrait id={l.id} kind={l.kind ?? "professional"} name={l.name} photo={photo} skills={l.capabilities.length ? l.capabilities : l.categories} />
      <div className="vy-who-text">
      <Morph name={`listing-${l.id}`}>
        <h3 className="vy-who-name">
          <Link href={routes.listing(l.id)} transitionTypes={["vy-forward"]} className="vy-pcard-link" onClick={grow.claim}>
            {l.name}
          </Link>
        </h3>
      </Morph>
      {(own || seeking || (sponsored && !profession)) && (
        <span className="vy-ocard-tags">
          {sponsored && !profession && <span className="vy-badge vy-badge-sponsored">{t("explore:card.sponsored")}</span>}
          {own && <span className="vy-badge vy-badge-own">{t("explore:biz.yourProfile")}</span>}
          {seeking && (
            <span className="vy-badge vy-badge-verified">
              {l.intent_state === "looking" ? t("listings:detail.intentLooking") : t("listings:detail.intentOpen")}
            </span>
          )}
        </span>
      )}
      {what && <p className="vy-pcard-what">{what}</p>}

      {(l.locality || away) && (
        <p className="vy-ocard-line">
          <MapPin size={15} strokeWidth={2} aria-hidden="true" />
          <span>{l.locality}{l.locality && away && ", "}{away && <span className="vy-who-km">{away}</span>}</span>
        </p>
      )}
      {reputation && (
        <p className="vy-ocard-line">
          {!isNew && <ThumbsUp size={15} strokeWidth={2} aria-hidden="true" />}
          <span>{reputation}</span>
        </p>
      )}

      {l.paid_on_time?.shown && (
        <p className="vy-ocard-line">
          <PaidOnTimeLine value={l.paid_on_time} />
        </p>
      )}

      {trust && (
        <p className="vy-ocard-trust">
          <BadgeCheck size={16} strokeWidth={2} aria-hidden="true" />
          {trust}
        </p>
      )}

      {(canAsk || canCall) && (
        <div className="vy-pcard-actions">
          {canAsk && (
            <Link href={seeking ? `${routes.enquireListing(l.id)}&intent=hire` : routes.enquireListing(l.id)} className="vy-btn vy-btn-soft">
              <MessageSquareText size={18} strokeWidth={2} aria-hidden="true" />
              {profession?.contact_label ?? (seeking ? t("explore:biz.inviteToApply") : t("explore:biz.askPrice"))}
            </Link>
          )}
          {canCall && (
            <a href={`tel:${l.primary_phone}`} className="vy-btn vy-btn-soft">
              <Phone size={18} strokeWidth={2} aria-hidden="true" />
              {t("explore:biz.call")}
            </a>
          )}
        </div>
      )}
      </div>
    </article>
    </CardGrow>
  );
}
