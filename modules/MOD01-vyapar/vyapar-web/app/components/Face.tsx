"use client";
// A person: their own photo when they added one, else the first letter of their name.
import { useTranslation } from "react-i18next";
import { useSdk } from "@/lib/sdk/react";
import { monogram } from "@/lib/monogram";

export default function Face({ name, photo, className = "" }: { name: string | null | undefined; photo?: string | null; className?: string }) {
  const { t } = useTranslation("profile");
  const sdk = useSdk();
  if (!photo) return <span className={`vy-acct-monogram ${className}`} aria-hidden="true">{monogram(name)}</span>;
  // eslint-disable-next-line @next/next/no-img-element -- already shrunk by PhotoPicker; served by the API
  return <img loading="lazy" className={`vy-face ${className}`} src={sdk.uploads.resolveUrl(photo)} alt={t("photo.alt", { name: name ?? "" })} width={96} height={96} decoding="async" />;
}
