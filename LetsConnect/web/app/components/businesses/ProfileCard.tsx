"use client";

// One person or business as a row: who and what on the left, where and how
// they are rated in the middle, the action on the right.
import Link from "next/link";
import { useTranslation } from "react-i18next";
import { BadgeCheck, Phone } from "lucide-react";
import type { SearchResult } from "@/lib/sdk";
import { useRoutes } from "@/app/host/HostProvider";
import { Morph } from "@/app/components/Screen";
// [Trust pack] profession rules, council registrations, paid on time
import { restrictedProfession } from "@/app/components/trust/Profession";
import { PaidOnTimeLine } from "@/app/components/trust/PaidOnTime";

const TRUST_ORDER = ["verified_business", "verified_professional", "verified", "id_verified", "top_rated", "rising"];

export default function ProfileCard({ result, sponsored = false }: { result: SearchResult; sponsored?: boolean }) {
  const { t } = useTranslation(["discover", "explore", "reviews"]);
  const routes = useRoutes();
  const l = result.listing;
  const what = (l.capability_labels.length ? l.capability_labels : l.category_labels).join(", ");
  const place = [
    l.locality,
    // "10,699 km away" helps nobody: the distance shows only when it is local
    result.distance_km != null && result.distance_km <= 200 ? result.distance_label : null,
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
  const canCall = !own && !!l.primary_phone;
  const rep = profession ? null : l.reputation;
  const reputation = !rep
    ? null
    : rep.new_on_letsconnect || rep.interactions === 0
      ? t("reviews:newOnLetsConnect")
      : t("reviews:recommendShort", { m: rep.recommends, n: rep.interactions });

  return (
    <article className="lc-person">
      <span className="lc-person-mark" aria-hidden="true">{l.name.trim().charAt(0).toUpperCase()}</span>
      <div className="lc-person-who">
        <Morph name={`listing-${l.id}`}>
          <h3><Link href={routes.listing(l.id)} transitionTypes={["vy-forward"]}>{l.name}</Link></h3>
        </Morph>
        {l.headline && <p>{l.headline}</p>}
        {what && <p className="lc-person-skills">{what}</p>}
      </div>
      <div className="lc-person-facts">
        {place && <span>{place}</span>}
        {reputation && <span>{reputation}</span>}
        {l.paid_on_time?.shown && <PaidOnTimeLine value={l.paid_on_time} />}
        {trust && <strong><BadgeCheck size={16} aria-hidden="true" /> {trust}</strong>}
        {sponsored && !profession && <span className="vy-badge vy-badge-sponsored">{t("explore:card.sponsored")}</span>}
        {own && <span>{t("explore:biz.yourProfile")}</span>}
      </div>
      <div className="lc-person-act">
        {canAsk && <Link href={routes.enquireListing(l.id)} className="vy-btn vy-btn-secondary">{profession?.contact_label ?? t("explore:biz.askPrice")}</Link>}
        {canCall && <a href={`tel:${l.primary_phone}`} className="vy-btn vy-btn-ghost"><Phone size={18} aria-hidden="true" /> {t("explore:biz.call")}</a>}
      </div>
    </article>
  );
}
