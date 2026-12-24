"use client";

import Link from "next/link";
import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import { Award, Bell, CalendarCheck, CircleAlert, Star, Wallet, type LucideIcon } from "lucide-react";
import { api, type Notification } from "@/lib/api";
import { dateTime, money, relative } from "@/lib/format";
import { Empty, Pending, useAsync } from "@/components/ui";
import { badgeLabel } from "@/components/Badges";
import { useIdentity } from "@/lib/identity";

const ICON: Record<string, LucideIcon> = { booking: CalendarCheck, review: Star, payout: Wallet, payment: Wallet, badge: Award, dispute: CircleAlert };

export default function NotificationsPage() {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const { reload } = useIdentity();
  const { data, error, reload: load } = useAsync(() => api<Notification[]>("/me/notifications"), []);
  useEffect(() => { void api("/me/notifications/read", { method: "POST" }).then(reload).catch(() => {}); }, [reload]);

  const text = (n: Notification) => {
    const p = n.params as Record<string, string | number>;
    if (n.kind === "badge.earned") return t("notif.badge.earned", { badge: badgeLabel(t, String(p.badge_id), Number(p.n)) });
    return t(`notif.${n.kind}`, { ...p, when: p.starts_at ? dateTime(String(p.starts_at), lang) : "", amount: p.amount_minor !== undefined ? money(Number(p.amount_minor), "INR", lang) : "", refund: money(Number(p.refund_minor ?? 0), "INR", lang), by: p.by ? t(`notif_by.${p.by}`) : "", defaultValue: n.kind });
  };
  return (
    <div className="wrap page stack" style={{ maxWidth: 760 }}>
      <h1 style={{ fontSize: "clamp(1.7rem,3vw,2.3rem)" }}>{t("nav.notifications")}</h1>
      {!data ? <Pending error={error} onRetry={() => void load()} h={60} n={4} /> : !data.length ? <Empty title={t("notif.empty")} /> : (
        <div className="card list notes">
          {data.map((n) => {
            const Icon = ICON[n.kind.split(".")[0]] ?? Bell;
            const inner = <><span className="tile-icon sm" data-new={!n.read_at}><Icon size={16} strokeWidth={1.7} aria-hidden /></span><div className="grow small" style={{ fontWeight: n.read_at ? 400 : 600 }}>{text(n)}</div><div className="tiny muted">{relative(n.created_at, lang)}</div></>;
            return n.booking_id ? <Link key={n.id} href={`/bookings/${n.booking_id}`} className="item">{inner}</Link> : <div key={n.id} className="item">{inner}</div>;
          })}
        </div>
      )}
    </div>
  );
}
