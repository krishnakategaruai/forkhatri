"use client";
// [Design sweep 2026-12-22] Vyapar's own "page not found": the ledger empty
// state and one way back, instead of the framework's bare 404 line.
import Link from "next/link";
import { useTranslation } from "react-i18next";
import { EmptyState } from "@/app/components/States";
import Scene from "@/app/components/art/Scene";
import Screen from "@/app/components/Screen";

export default function NotFound() {
  const { t } = useTranslation(["common"]);
  return (
    <Screen>
      <EmptyState
        art={<Scene name="shut" className="vy-empty-art" />}
        as="h1"
        title={t("common:state.pageMissing")}
        body={t("common:state.pageMissingBody")}
        action={
          <Link className="vy-btn vy-btn-primary" href="/">
            {t("common:state.backToDiscover")}
          </Link>
        }
      />
    </Screen>
  );
}
