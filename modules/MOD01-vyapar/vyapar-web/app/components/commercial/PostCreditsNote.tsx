"use client";

// [FR78] Beside every Publish or Renew button: how many posts are left, said
// before the tap. With none left it says when the next free ones come and
// links to buying more; the draft stays saved.
import Link from "next/link";
import { useTranslation } from "react-i18next";
import { useSdk } from "@/lib/sdk/react";
import { useResource } from "@/app/hooks/useResource";
import { formatDateIN } from "@/lib/money";

export default function PostCreditsNote() {
  const { t, i18n } = useTranslation(["commercial"]);
  const sdk = useSdk();
  const { data } = useResource(() => sdk.commercial.postCredits(), [sdk]);
  if (!data?.enabled) return null;
  const next = data.sources.map((s) => s.resets_at).filter((x): x is string => !!x).sort()[0];
  return (
    <p className="vy-muted" role="status">
      {data.left > 0 ? t("commercial:credits.usesOne", { count: data.left }) : t("commercial:credits.noneLeft", { date: next ? formatDateIN(next, i18n.language) : "" })}{" "}
      <Link className="vy-link-btn" href="/credits">{data.left > 0 ? t("commercial:credits.details") : t("commercial:credits.getMore")}</Link>
    </p>
  );
}
