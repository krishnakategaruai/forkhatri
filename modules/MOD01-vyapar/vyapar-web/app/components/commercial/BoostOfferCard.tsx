"use client";

// [FR79] Shown to the poster of a live post with few replies, and only when
// there are people nearby who do this work. It states the facts and the free
// thing to try as well as the paid one; no reach promise, no countdown.
import Link from "next/link";
import { useTranslation } from "react-i18next";
import { Megaphone } from "lucide-react";
import { useSdk } from "@/lib/sdk/react";
import { useResource } from "@/app/hooks/useResource";
import { useRoutes } from "@/app/host/HostProvider";
import "@/app/styles/deals-2026.css";

export default function BoostOfferCard({ opportunityId }: { opportunityId: string }) {
  const { t } = useTranslation(["commercial"]);
  const sdk = useSdk();
  const routes = useRoutes();
  const { data } = useResource(() => sdk.commercial.promotionOffer(opportunityId), [opportunityId, sdk]);
  if (!data?.offer) return null;
  return (
    <section className="vy-dl-sec" aria-labelledby="boost-offer">
      <div className="vy-dl-sec-head">
        <span className="vy-dl-tile vy-dl-tile-brand" aria-hidden="true"><Megaphone size={20} strokeWidth={1.75} /></span>
        <h2 id="boost-offer" className="vy-card-title">{t("commercial:offer.title", { count: data.replies, days: data.days_live })}</h2>
      </div>
      <p className="vy-dl-hint">{t("commercial:offer.body")}</p>
      <p className="vy-dl-hint">{t("commercial:offer.freeTip")}</p>
      <Link className="vy-btn vy-btn-secondary" style={{ alignSelf: "flex-start" }} href={routes.boost("opportunity", opportunityId)}>
        {data.included ? t("commercial:offer.useIncluded") : t("commercial:offer.see")}
      </Link>
    </section>
  );
}
