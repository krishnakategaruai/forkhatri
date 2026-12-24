"use client";

import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { api, type Policy } from "@/lib/api";
import { Pending, useAct } from "@/components/ui";

type Settings = { platform_fee_percent: number; cancellation_policy: Policy; payout_hold_hours: number; review_window_days: number; retention_recording_days: number; retention_file_days: number };

export default function AdminSettings() {
  const { t } = useTranslation();
  const act = useAct();
  const [error, setError] = useState<unknown>(null);
  const load = () => { void api<Settings>("/admin/settings").then((r) => { setS(r); setError(null); }).catch(setError); };
  const [s, setS] = useState<Settings | null>(null);
  useEffect(load, []);
  if (!s) return <Pending error={error} onRetry={load} h={80} n={2} />;
  const save = (key: keyof Settings, value: unknown) => act(() => api(`/admin/settings/${key}`, { method: "PUT", body: { value } }), t("common.saved"));
  const pol = s.cancellation_policy;
  const setTier = (i: number, k: "min_hours_before" | "refund_percent", v: number) => setS({ ...s, cancellation_policy: { ...pol, seeker: pol.seeker.map((tier, j) => (j === i ? { ...tier, [k]: v } : tier)) } });
  const num = (label: string, value: number, unit: string, set: (n: number) => void, floor = 0) => (
    <span className="unit"><input className="input num" inputMode="decimal" aria-label={label} value={value} onChange={(e) => set(Number(e.target.value) || floor)} /><i>{unit}</i></span>
  );
  const saveBtn = (key: keyof Settings, value: unknown) => <button className="btn btn-secondary btn-sm" onClick={() => void save(key, value)}>{t("common.save")}</button>;
  const policy = (patch: Partial<Policy>) => setS({ ...s, cancellation_policy: { ...pol, ...patch } });
  return (
    <div className="settings">
      <section className="card card-pad stack">
        <div className="stack" style={{ gap: 4 }}><h3>{t("book.cancellation")}</h3><p className="small muted">{t("admin.policy_hint")}</p></div>
        <div className="set-list">
          <div className="eyebrow" style={{ textAlign: "right" }}>{t("admin.refund")}</div>
          {pol.seeker.map((tier, i) => (
            <div key={i} className="set-row tier">
              <span className="m">{t("admin.tier_at_least")} {num(t("admin.hours_before"), tier.min_hours_before, "", (n) => setTier(i, "min_hours_before", n))} {t("admin.hours_before")}</span>
              {num(t("admin.refund"), tier.refund_percent, "%", (n) => setTier(i, "refund_percent", n))}
            </div>
          ))}
          <div className="set-row"><span>{t("policy.provider_cancels_label")}</span>{num(t("policy.provider_cancels_label"), pol.provider_cancel_refund_percent, "%", (n) => policy({ provider_cancel_refund_percent: n }))}</div>
          <div className="set-row"><span>{t("policy.seeker_no_show_label")}</span>{num(t("policy.seeker_no_show_label"), pol.seeker_no_show_refund_percent, "%", (n) => policy({ seeker_no_show_refund_percent: n }))}</div>
          <div className="set-row"><span>{t("policy.provider_no_show_label")}</span>{num(t("policy.provider_no_show_label"), pol.provider_no_show_refund_percent, "%", (n) => policy({ provider_no_show_refund_percent: n }))}</div>
        </div>
        <div>{saveBtn("cancellation_policy", pol)}</div>
      </section>
      <div className="stack">
        <section className="card card-pad stack">
          <div className="stack" style={{ gap: 4 }}><h3>{t("admin.fee_title")}</h3><p className="small muted">{t("admin.fee_hint")}</p></div>
          <div className="row">{num(t("admin.fee_title"), s.platform_fee_percent, "%", (n) => setS({ ...s, platform_fee_percent: n }))}{saveBtn("platform_fee_percent", s.platform_fee_percent)}</div>
        </section>
        <section className="card card-pad stack">
          <div className="stack" style={{ gap: 4 }}><h3>{t("admin.retention")}</h3><p className="small muted">{t("admin.retention_hint")}</p></div>
          <div className="set-list">
            <div className="set-row"><span>{t("admin.retention_recordings")}</span><span className="m">{num(t("admin.retention_recordings"), s.retention_recording_days, t("admin.days"), (n) => setS({ ...s, retention_recording_days: n }), 1)}{saveBtn("retention_recording_days", s.retention_recording_days)}</span></div>
            <div className="set-row"><span>{t("admin.retention_files")}</span><span className="m">{num(t("admin.retention_files"), s.retention_file_days, t("admin.days"), (n) => setS({ ...s, retention_file_days: n }), 1)}{saveBtn("retention_file_days", s.retention_file_days)}</span></div>
          </div>
        </section>
        <section className="card card-pad stack">
          <h3>{t("admin.payout_hold")}</h3>
          <div className="row">{num(t("admin.payout_hold"), s.payout_hold_hours, t("admin.hours"), (n) => setS({ ...s, payout_hold_hours: n }))}{saveBtn("payout_hold_hours", s.payout_hold_hours)}</div>
        </section>
      </div>
    </div>
  );
}
