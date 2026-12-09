"use client";

import Link from "next/link";
import { useTranslation } from "react-i18next";
import type { OpportunityCard } from "@/lib/sdk";
import { useRoutes } from "@/app/host/HostProvider";
import { SharedHoursLine } from "./SharedHours";

/** On a wide screen a tap opens the post beside the list; on a phone it opens its page. */
export const SPLIT = "(min-width: 1080px)";

export default function PostRow({ item, selected, onSelect }: { item: OpportunityCard; selected: boolean; onSelect: () => void }) {
  const { t } = useTranslation(["lc", "opportunities", "explore"]);
  const routes = useRoutes();
  const days = item.posted_days_ago;
  const posted = days == null ? null : days === 0 ? t("explore:card.agoToday") : days === 1 ? t("explore:card.agoYesterday") : t("explore:card.agoDays", { days });
  const place =
    item.work_mode === "remote"
      ? t("lc:row.remote")
      : [item.location_label ?? item.location, item.work_mode === "both" ? t("lc:row.orRemote") : null].filter(Boolean).join(" ");
  return (
    <li className="lc-row" data-selected={selected || undefined}>
      <Link
        href={routes.opportunity(item.id)}
        aria-current={selected ? "true" : undefined}
        onClick={(e) => {
          if (e.metaKey || e.ctrlKey || e.shiftKey || !window.matchMedia(SPLIT).matches) return;
          e.preventDefault();
          onSelect();
        }}
      >
        <span className="lc-row-kind" data-kind={item.type}>{t(`opportunities:type.${item.type}`)}</span>
        <strong className="lc-row-title">{item.title}</strong>
        <span className="lc-row-pay">{item.compensation_label ?? item.compensation ?? t("lc:row.payOpen")}</span>
        <span className="lc-row-meta">
          {[item.submitter_name, place, posted].filter(Boolean).map((x) => <span key={x}>{x}</span>)}
          <SharedHoursLine zone={item.poster_timezone} />
        </span>
      </Link>
    </li>
  );
}
