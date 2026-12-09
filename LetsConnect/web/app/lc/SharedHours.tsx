"use client";

// The poster's local time and the working hours you share. Line = one quiet
// line for a list row; Band = the 24-hour picture in the post itself.
import { useTranslation } from "react-i18next";
import { useAccount } from "@/lib/account";
import { dateLocale } from "@/lib/i18n/languages";
import { clockIn, overlap } from "./time";
import { useNow } from "./useNow";

function useOverlap(zone: string | null | undefined) {
  const now = useNow();
  const { i18n } = useTranslation();
  const { account } = useAccount();
  if (!zone || !now) return null;
  const o = overlap(account.timezone, zone, now);
  return o && { ...o, clock: clockIn(zone, now, dateLocale(i18n.language)), same: o.hours === 9 };
}

export function SharedHoursLine({ zone }: { zone?: string | null }) {
  const { t } = useTranslation("lc");
  const o = useOverlap(zone);
  if (!o || o.same) return null;
  return <span className="lc-hours-line">{o.hours >= 1 ? t("hours.line", { count: Math.round(o.hours) }) : t("hours.none")}</span>;
}

export function SharedHoursBand({ zone, name }: { zone?: string | null; name: string | null }) {
  const { t } = useTranslation("lc");
  const o = useOverlap(zone);
  if (!o) return null;
  const who = name?.split(" ")[0] ?? t("hours.poster");
  return (
    <section className="lc-band" aria-label={t("hours.title")}>
      <div className="lc-band-head">
        <strong>{t("hours.now", { time: o.clock, name: who })}</strong>
        <span>{o.same ? t("hours.same") : o.hours >= 1 ? t("hours.line", { count: Math.round(o.hours) }) : t("hours.none")}</span>
      </div>
      <div className="lc-band-cells" aria-hidden="true">
        {o.cells.map((c, h) => (
          <i key={h} data-mine={c.mine || undefined} data-theirs={c.theirs || undefined} />
        ))}
      </div>
      <div className="lc-band-scale" aria-hidden="true">
        <span>0</span><span>6</span><span>12</span><span>18</span><span>24</span>
      </div>
      <p className="lc-band-key">
        <span><i data-k="both" /> {t("hours.keyBoth")}</span> <span><i data-k="theirs" /> {who}</span> <span><i data-k="mine" /> {t("hours.keyMine")}</span>
      </p>
    </section>
  );
}
