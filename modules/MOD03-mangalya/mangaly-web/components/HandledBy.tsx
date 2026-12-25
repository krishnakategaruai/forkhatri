"use client";

import { useTranslation } from "react-i18next";

import { relationKey } from "@/lib/homeCircle";
import type { HandledByInfo } from "@/lib/profile";

/* [DEC-V1-038] Who is on the other side of a profile, so a family knows whether
   the bride or groom, or a parent, will read what they send. The server works it
   out; nobody chooses it, and it never carries a name. */
export default function HandledBy({ by, className = "" }: { by?: HandledByInfo | null; className?: string }) {
  const { t } = useTranslation(["common", "circle"]);
  if (!by) return null;
  const who = by.gender === "female" || by.gender === "male" ? by.gender : "other";
  const text =
    by.kind !== "family"
      ? t(`common:handled.${by.kind}.${who}`)
      : by.role
        ? t(`common:handled.family.${who}`, { relation: t(relationKey(by.relation, by.role)).toLowerCase() })
        : t(`common:handled.someone.${who}`);
  return (
    <span className={`handledby ${className}`.trim()}>
      <svg viewBox="0 0 24 24" aria-hidden="true">
        {by.kind === "self" ? (
          <path d="M12 11.5a3.6 3.6 0 1 0 0-7.2 3.6 3.6 0 0 0 0 7.2zM5 20c.6-3.6 3.4-5.6 7-5.6s6.4 2 7 5.6" />
        ) : (
          <path d="M9 11.5a3.2 3.2 0 1 0 0-6.4 3.2 3.2 0 0 0 0 6.4zM3 19.5c.5-3.2 2.9-5 6-5s5.500 1.800 6 5M16 11.300a2.700 2.700 0 1 0-1-5.200M17 14.700c2.200.300 3.700 1.900 4 4.300" />
        )}
      </svg>
      <span>{text}</span>
    </span>
  );
}
