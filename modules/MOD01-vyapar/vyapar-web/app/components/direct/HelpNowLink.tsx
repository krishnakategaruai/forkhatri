"use client";

import Link from "next/link";
import { useTranslation } from "react-i18next";
import { ChevronRight, PhoneCall } from "lucide-react";

/** The way into "call someone nearby now", from Discover and Businesses. */
export default function HelpNowLink({ row = false }: { /** A compact row card inside the feed (Discover), not a button. */ row?: boolean } = {}) {
  const { t } = useTranslation(["explore"]);
  if (row)
    return (
      <Link href="/help-now" className="vy-helpnow-row">
        <span className="vy-helpnow-icon" aria-hidden="true">
          <PhoneCall size={18} strokeWidth={2} />
        </span>
        <span className="vy-helpnow-text">{t("explore:scope.helpNow")}</span>
        <ChevronRight size={18} strokeWidth={2} aria-hidden="true" />
      </Link>
    );
  return (
    <Link href="/help-now" className="vy-btn vy-btn-secondary">
      <PhoneCall size={18} strokeWidth={2} aria-hidden="true" />
      {t("explore:scope.helpNow")}
    </Link>
  );
}
