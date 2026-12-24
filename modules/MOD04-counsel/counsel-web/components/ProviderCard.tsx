"use client";

import Link from "next/link";
import { useTranslation } from "react-i18next";
import { Bookmark, Clock, Languages, MapPin, MessageCircle } from "lucide-react";
import type { TFunction } from "i18next";
import { api, type Card } from "@/lib/api";
import { money, dateShort, timeShort } from "@/lib/format";
import { MovingAvatar, Stars, VerifiedLine, useToast } from "@/components/ui";
import { AreaIcon, areaHue } from "@/components/AreaIcon";
import { BadgeRow } from "@/components/Badges";
import { burst } from "@/components/motion";
import { rememberCard } from "@/lib/preview";
import { useIdentity } from "@/lib/identity";
import { useState } from "react";

/** "Usually replies within …" from the consultant's median reply time (hours). */
export function replyLabel(t: TFunction, hours: number | null | undefined): string | null {
  if (hours === null || hours === undefined) return null;
  if (hours <= 1) return t("reply.hour");
  if (hours < 24) return t("reply.hours", { count: Math.ceil(hours) });
  return t("reply.days", { count: Math.ceil(hours / 24) });
}

/** "In your city" or "About 250 km away" when the viewer has chosen a city. */
export function distanceLabel(t: TFunction, km: number | null | undefined): string | null {
  if (km === null || km === undefined) return null;
  return km <= SAME_CITY_KM ? t("near.same_city") : t("near.km_away", { n: km });
}
const SAME_CITY_KM = 30;

export function ProviderCard({ c }: { c: Card }) {
  const { t, i18n } = useTranslation();
  const { me } = useIdentity();
  const toast = useToast();
  const [saved, setSaved] = useState(c.saved);
  // Only the card that was pressed travels; the same person may be on this page twice.
  const [leaving, setLeaving] = useState(false);
  const lang = i18n.language;
  const primary = c.expertise.find((e) => e.primary) ?? c.expertise[0];

  const toggleSave = async (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (!me) { toast(t("auth.signin_to_save")); return; }
    const next = !saved;
    setSaved(next);
    if (next) burst(e.currentTarget);
    try { await api(`/me/saved/${c.id}`, { method: next ? "PUT" : "DELETE" }); } catch { setSaved(!next); }
  };

  return (
    <Link href={`/p/${c.id}`} transitionTypes={["forward"]} onClick={() => { rememberCard(c); setLeaving(true); }} className={`pcard fade-in ${areaHue(primary?.id)}`}>
      <span className="pcard-art" aria-hidden><AreaIcon id={primary?.id ?? ""} size={92} /></span>
      <div className="pcard-head">
        <MovingAvatar person={c.id} on={leaving} name={c.name} url={c.photo_url} size={68} />
        <div className="pcard-who">
          <div className="name">{c.name}</div>
          {primary && <div className="tiny muted">{primary.name}{primary.years ? `, ${t("card.years", { n: primary.years })}` : ""}</div>}
          {c.available_now && <span className="live-tag"><span className="presence" data-on="true" />{t("offers.available_now")}</span>}
        </div>
        <button className="icon-btn save-btn" onClick={toggleSave} aria-label={saved ? t("card.unsave") : t("card.save")} aria-pressed={saved}>
          <Bookmark size={19} strokeWidth={1.6} fill={saved ? "currentColor" : "none"} />
        </button>
      </div>
      <p className="headline clamp-2">{c.headline}</p>
      <div className="meta">
        <Stars value={c.rating} count={c.review_count} />
        {c.completed > 0 && <span>{t("card.completed_count", { count: c.completed })}</span>}
        {c.city && <span className="m"><MapPin size={13} aria-hidden />{c.city}{distanceLabel(t, c.distance_km) && `, ${distanceLabel(t, c.distance_km)}`}</span>}
        {replyLabel(t, c.reply_hours) && <span className="m"><MessageCircle size={13} aria-hidden />{replyLabel(t, c.reply_hours)}</span>}
        <span className="m"><Languages size={13} aria-hidden />{c.languages.map((l) => t(`lang.${l}`)).join(", ")}</span>
      </div>
      <VerifiedLine dims={c.verified} />
      {((c.badges?.length ?? 0) > 0 || (c.why?.length ?? 0) > 0) && (
        <div className="pcard-tags">
          {c.badges && <BadgeRow badges={c.badges} small />}
          {c.why?.map((w) => <span key={w} className="tag">{t(`why.${w}`)}</span>)}
        </div>
      )}
      <div className="foot">
        <div className="foot-info">
          <div><span className="tiny muted">{t("card.from")} </span><span className="price num">{money(c.from_minor, c.currency, lang)}</span></div>
          {c.available_now ? (
            <span className="m tiny" style={{ color: "var(--ok)" }}><Clock size={12} aria-hidden />{t("offers.start_now")}</span>
          ) : c.next_slot ? (
            <span className="m tiny muted"><Clock size={12} aria-hidden />{t("card.next", { when: `${dateShort(c.next_slot, lang)} ${timeShort(c.next_slot, lang)}` })}</span>
          ) : (
            <span className="tiny muted">{t("card.no_slots")}</span>
          )}
        </div>
        <span className="btn btn-primary btn-sm">{t("card.book")}</span>
      </div>
    </Link>
  );
}
