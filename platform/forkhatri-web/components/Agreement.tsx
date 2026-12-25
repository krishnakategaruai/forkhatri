"use client";

/** The two boxes every member ticks: 18 or older, and the privacy policy. Never ticked in advance. */
import type { Translate } from "@/lib/i18n";

export type Ticks = { adult: boolean; policy: boolean };

export default function Agreement({ t, value, onChange }: { t: Translate; value: Ticks; onChange: (next: Ticks) => void }) {
  return (
    <div className="agree">
      <label className="agree-row">
        <input type="checkbox" checked={value.adult} onChange={(event) => onChange({ ...value, adult: event.target.checked })} />
        <span>{t("agreeAdult")}</span>
      </label>
      <label className="agree-row">
        <input type="checkbox" checked={value.policy} onChange={(event) => onChange({ ...value, policy: event.target.checked })} />
        <span>{t("agreePolicy")}</span>
      </label>
      <a className="agree-link" href="/privacy" target="_blank" rel="noopener">
        {t("readPolicy")}
      </a>
    </div>
  );
}
