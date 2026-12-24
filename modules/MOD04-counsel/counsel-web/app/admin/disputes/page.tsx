"use client";

import Link from "next/link";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { api } from "@/lib/api";
import { dateTime, money } from "@/lib/format";
import { Avatar, Empty, Pending, StatusTag, useAct, useAsync } from "@/components/ui";

type Dispute = { id: string; booking_id: string; reason: string; created_at: string; service_title: string; gross_minor: number; refund_minor: number; currency: string; booking_status: string; seeker_name: string; provider_name: string; opened_by_name: string | null; starts_at: string; by_counsel: boolean; attendance: { seeker_joined: boolean; provider_joined: boolean; together_seconds: number } | null };

export default function AdminDisputes() {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const act = useAct();
  const { data, error, reload } = useAsync(() => api<Dispute[]>("/admin/disputes"), []);
  const [form, setForm] = useState<Record<string, { pct: string; resolution: string }>>({});
  const decide = (d: Dispute) => act(async () => {
    const f = form[d.id];
    await api(`/admin/disputes/${d.id}/decide`, { body: { refund_percent: Number(f.pct), resolution: f.resolution } });
    await reload();
  }, t("common.saved"));
  // The percent must be typed: an empty box is not a decision to refund nothing.
  const ready = (d: Dispute) => { const f = form[d.id]; return !!f?.resolution.trim() && f.pct !== "" && Number(f.pct) <= 100; };
  if (!data) return <Pending error={error} onRetry={() => void reload()} h={120} n={2} />;
  if (!data.length) return <Empty title={t("admin.no_disputes")} />;
  return (
    <div className="stack">
      {data.map((d) => (
        <div key={d.id} className="card card-pad stack">
          <div className="disp-head">
            <div className="stack" style={{ gap: 6 }}>
              <div className="row"><StatusTag status={d.booking_status} /><span className="tiny muted">{dateTime(d.starts_at, lang)}</span></div>
              <Link href={`/bookings/${d.booking_id}`} className="serif" style={{ fontSize: "1.3rem" }}>{d.service_title}</Link>
              <div className="row small">
                {[d.seeker_name, d.provider_name].map((n, i) => <span key={i} className="m"><Avatar name={n} size={24} />{n}</span>)}
              </div>
            </div>
            <div className="disp-money"><div className="glance-v">{money(d.gross_minor, d.currency, lang)}</div>{d.refund_minor ? <div className="tiny muted">{t("booking.refunded")} {money(d.refund_minor, d.currency, lang)}</div> : null}</div>
          </div>
          <p className="small">{d.by_counsel ? t("admin.attendance_reason") : <><span className="muted">{t("admin.opened_by", { name: d.opened_by_name ?? "" })}:</span> {d.reason}</>}</p>
          {d.attendance && (
            <div className="row small inset">
              <span className="muted">{t("admin.room_record")}</span>
              <span className={`tag ${d.attendance.seeker_joined ? "tag-ok" : ""}`}>{t(d.attendance.seeker_joined ? "admin.joined" : "admin.not_joined", { name: d.seeker_name })}</span>
              <span className={`tag ${d.attendance.provider_joined ? "tag-ok" : ""}`}>{t(d.attendance.provider_joined ? "admin.joined" : "admin.not_joined", { name: d.provider_name })}</span>
              <span>{t("admin.together", { n: Math.floor(d.attendance.together_seconds / 60) })}</span>
            </div>
          )}
          <div className="disp-form">
            <label className="field"><span className="label">{t("admin.refund_pct")}</span><input className="input" inputMode="numeric" value={form[d.id]?.pct ?? ""} onChange={(e) => setForm({ ...form, [d.id]: { ...(form[d.id] ?? { resolution: "" }), pct: e.target.value.replace(/\D/g, "") } })} placeholder="0–100" /></label>
            <label className="field"><span className="label">{t("admin.resolution")}</span><input className="input" value={form[d.id]?.resolution ?? ""} onChange={(e) => setForm({ ...form, [d.id]: { ...(form[d.id] ?? { pct: "" }), resolution: e.target.value } })} /></label>
          </div>
          <div><button className="btn btn-primary btn-sm" disabled={!ready(d)} onClick={() => void decide(d)}>{t("admin.resolve")}</button></div>
        </div>
      ))}
    </div>
  );
}
