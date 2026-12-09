"use client";

import Link from "next/link";
import { useTranslation } from "react-i18next";
import { PhoneCall } from "lucide-react";

/** The way into "call someone nearby now", from Discover and Businesses. */
export default function HelpNowLink() {
  const { t } = useTranslation(["explore"]);
  return (
    <Link href="/help-now" className="vy-btn vy-btn-secondary">
      <PhoneCall size={18} strokeWidth={2} aria-hidden="true" />
      {t("explore:scope.helpNow")}
    </Link>
  );
}
