"use client";
// [Owner round 2026-12-20] Shown on Discover while a member is looking
// around before the start: one quiet line and the way back to it.
import Link from "next/link";
import { useTranslation } from "react-i18next";

export default function BrowsingNote() {
  const { t } = useTranslation(["firstRun"]);
  return (
    <p className="vy-start-browsing" role="note">
      <span>{t("firstRun:start.browsing.line")}</span>{" "}
      <Link className="vy-link-btn" href="/first-run">
        {t("firstRun:start.browsing.finish")}
      </Link>
    </p>
  );
}
