"use client";

import { useTranslation } from "react-i18next";
import { TabNav } from "@/components/TabNav";

const TABS = [
  ["/provide", "provide.tab.overview"],
  ["/provide/bookings", "provide.tab.bookings"],
  ["/provide/profile", "provide.tab.profile"],
  ["/provide/services", "provide.tab.services"],
  ["/provide/availability", "provide.tab.availability"],
  ["/provide/earnings", "provide.tab.earnings"],
] as const;

export default function ProvideLayout({ children }: { children: React.ReactNode }) {
  const { t } = useTranslation();
  return (
    <div className="wrap page stack">
      <div className="stack" style={{ gap: 4 }}>
        <span className="eyebrow">{t("provide.eyebrow")}</span>
        <h1 style={{ fontSize: "clamp(1.7rem,3vw,2.3rem)" }}>{t("provide.title")}</h1>
      </div>
      <TabNav label={t("provide.title")} tabs={TABS.map(([href, key]) => ({ href, label: t(key) }))} />
      {children}
    </div>
  );
}
