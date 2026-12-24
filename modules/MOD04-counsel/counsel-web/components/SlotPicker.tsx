"use client";

import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { dayKey, timeShort, timeZoneLabel } from "@/lib/format";
import { useNow } from "@/components/ui";

/** Pick a day, then a time. Used to book and to move a booking. */
export function SlotPicker({ slots, value, onChange, availableNow = false }: { slots: string[]; value: string | null; onChange: (iso: string | null) => void; availableNow?: boolean }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const locale = lang === "en" ? "en-IN" : `${lang}-IN`;
  const now = useNow(15000);
  const [picked, setPicked] = useState<string | null>(null);
  const days = useMemo(() => {
    const m = new Map<string, string[]>();
    for (const iso of slots) { const k = dayKey(iso); m.set(k, [...(m.get(k) ?? []), iso]); }
    return [...m.entries()];
  }, [slots]);
  const day = days.some(([k]) => k === picked) ? picked : days[0]?.[0] ?? null;
  const isNow = (iso: string) => availableNow && new Date(iso).getTime() - now < 10 * 60000;

  return (
    <>
      <div className="slot-days" role="tablist">
        {days.map(([k, list]) => {
          const d = new Date(list[0]);
          return (
            <button key={k} type="button" role="tab" aria-selected={day === k} className={`slot-day ${day === k ? "on" : ""}`} onClick={() => { setPicked(k); onChange(null); }}>
              <div className="tiny">{new Intl.DateTimeFormat(locale, { weekday: "short" }).format(d)}</div>
              <div className="d">{d.getDate()}</div>
              <div className="tiny">{new Intl.DateTimeFormat(locale, { month: "short" }).format(d)}</div>
            </button>
          );
        })}
      </div>
      <p className="tiny muted">{t("book.times_in", { tz: timeZoneLabel(lang) })}</p>
      <div className="slots" key={day}>
        {(days.find(([k]) => k === day)?.[1] ?? []).map((iso) => (
          <button key={iso} type="button" className={`slot ${value === iso ? "on" : ""} ${isNow(iso) ? "slot-now" : ""}`} onClick={() => onChange(iso)} aria-pressed={value === iso}>{isNow(iso) ? t("offers.now") : timeShort(iso, lang)}</button>
        ))}
      </div>
    </>
  );
}
