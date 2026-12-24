"use client";

import Link from "next/link";
import { useTranslation } from "react-i18next";
import { errorCode, errorText } from "@/lib/errors";
import { Clock, Landmark, Smartphone } from "lucide-react";
import { MoneyRow } from "@/components/MoneyRow";
import { Count, burst } from "@/components/motion";
import { api } from "@/lib/api";
import { dateLong, money } from "@/lib/format";
import { Empty, Pending, StatusTag, useAsync, useToast } from "@/components/ui";
import { useState } from "react";

type Earn = {
  bookings: { id: string; service_title: string; starts_at: string; status: string; gross_minor: number; platform_fee_minor: number; refund_minor: number; provider_payable_minor: number; payout_status: string; currency: string; seeker_name: string }[];
  payouts: { id: string; amount_minor: number; currency: string; status: string; created_at: string; external_ref: string | null }[];
  questions: { id: string; service_title: string; answered_at: string; gross_minor: number; platform_fee_minor: number; provider_payable_minor: number; payout_status: string; currency: string; buyer_name: string | null }[];
  ready_minor: number; held_minor: number; hold_hours: number;
};
const PAYOUT_TAG: Record<string, string> = { paid: "tag-ok", requested: "tag-warn", failed: "tag-danger" };

export default function EarningsPage() {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const toast = useToast();
  const { data, error, reload } = useAsync(() => api<Earn>("/provide/earnings"), []);
  const { data: method, reload: reloadMethod } = useAsync(() => api<{ kind: string; holder_name: string; ifsc: string | null; last4: string } | null>("/provide/payout-method"), []);
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [pm, setPm] = useState({ kind: "upi", holder_name: "", upi_id: "", account_number: "", ifsc: "" });
  const saveMethod = async () => {
    try {
      await api("/provide/payout-method", { method: "PUT", body: pm.kind === "upi" ? { kind: "upi", holder_name: pm.holder_name, upi_id: pm.upi_id } : { kind: "bank", holder_name: pm.holder_name, account_number: pm.account_number, ifsc: pm.ifsc } });
      toast(t("common.saved")); setEditing(false); setPm({ kind: "upi", holder_name: "", upi_id: "", account_number: "", ifsc: "" }); await reloadMethod();
    } catch (e) { toast(errorText(t, e)); }
  };
  if (!data && errorCode(error) !== "not_a_provider") return <Pending error={error} onRetry={() => void reload()} h={80} n={3} />;
  if (!data) return <Empty title={t("provide.start_title")} action={<Link href="/provide/profile" className="btn btn-primary">{t("provide.start_cta")}</Link>} />;
  const cur = data.bookings[0]?.currency ?? data.questions[0]?.currency ?? "INR";
  const payout = async () => { if (!method) { toast(t("payout_method.required")); setEditing(true); return; } setBusy(true); try { const r = await api<{ amount_minor: number }>("/provide/payouts", { method: "POST" }); burst(null, 44); toast(t("earn.paid_toast", { amount: money(r.amount_minor, cur, lang) })); await reload(); } catch (e) { toast(errorText(t, e)); } finally { setBusy(false); } };

  return (
    <div className="stack-lg">
      <div className="earn-top">
      <section className="balance">
        <span className="eyebrow">{t("earn.ready")}</span>
        <div className="balance-v num"><Count value={data.ready_minor} format={(n) => money(n, cur, lang)} /></div>
        {data.held_minor > 0 && <div className="small m"><Clock size={14} aria-hidden />{t("earn.held", { amount: money(data.held_minor, cur, lang) })}</div>}
        <p className="tiny">{t("earn.hold_note_hours", { n: data.hold_hours })}</p>
        <button className="btn btn-lg" disabled={busy || data.ready_minor <= 0} onClick={() => void payout()}>{t("earn.request_payout")}</button>
      </section>
      <section className="card card-pad stack">
        <div className="between"><span className="eyebrow">{t("payout_method.title")}</span>{method && !editing && <button className="link small" onClick={() => setEditing(true)}>{t("common.edit")}</button>}</div>
        {method && !editing ? (
          <div className="paid-to"><span className="tile-icon">{method.kind === "upi" ? <Smartphone size={20} strokeWidth={1.6} aria-hidden /> : <Landmark size={20} strokeWidth={1.6} aria-hidden />}</span><div><div className="strong">{method.kind === "upi" ? t("payout_method.upi_masked", { last4: method.last4 }) : t("payout_method.bank_masked", { last4: method.last4, ifsc: method.ifsc })}</div><div className="small muted">{method.holder_name}</div></div></div>
        ) : (
          <>
            <div className="row">{["upi", "bank"].map((k) => <button key={k} className="chip" aria-pressed={pm.kind === k} onClick={() => setPm({ ...pm, kind: k })}>{t(`payout_method.${k}`)}</button>)}</div>
            <div className="grid grid-2">
              <label className="field"><span className="label">{t("payout_method.holder")}</span><input className="input" value={pm.holder_name} onChange={(e) => setPm({ ...pm, holder_name: e.target.value })} /></label>
              {pm.kind === "upi" ? (
                <label className="field"><span className="label">{t("payout_method.upi_id")}</span><input className="input" value={pm.upi_id} onChange={(e) => setPm({ ...pm, upi_id: e.target.value.trim() })} placeholder="name@bank" /></label>
              ) : (<>
                <label className="field"><span className="label">{t("payout_method.account")}</span><input className="input" inputMode="numeric" value={pm.account_number} onChange={(e) => setPm({ ...pm, account_number: e.target.value.replace(/\D/g, "") })} /></label>
                <label className="field"><span className="label">IFSC</span><input className="input" value={pm.ifsc} onChange={(e) => setPm({ ...pm, ifsc: e.target.value.toUpperCase() })} placeholder="SBIN0001234" /></label>
              </>)}
            </div>
            <p className="tiny muted">{t("payout_method.secure")}</p>
            <div className="row">{method && <button className="btn btn-ghost btn-sm" onClick={() => setEditing(false)}>{t("common.cancel")}</button>}<button className="btn btn-primary btn-sm" disabled={!pm.holder_name || (pm.kind === "upi" ? !pm.upi_id : !pm.account_number || !pm.ifsc)} onClick={() => void saveMethod()}>{t("common.save")}</button></div>
          </>
        )}
      </section>
      </div>

      <section className="stack">
        <h2>{t("earn.transactions")}</h2>
        {!data.bookings.length ? <p className="muted small">{t("earn.none")}</p> : (
          <div className="card list rows">
            {data.bookings.map((b) => (
              <MoneyRow key={b.id} href={`/bookings/${b.id}`} title={b.service_title} sub={`${b.seeker_name}, ${dateLong(b.starts_at, lang)}`}
                state={<><StatusTag status={b.status} />{b.payout_status !== "none" && <span className="tiny muted">{t(`payout.${b.payout_status}`)}</span>}</>}
                amount={money(Math.max(0, b.provider_payable_minor - b.refund_minor), b.currency, lang)}
                note={<>{t("earn.breakdown", { gross: money(b.gross_minor, b.currency, lang), fee: money(b.platform_fee_minor, b.currency, lang) })}{b.refund_minor ? `, ${t("booking.refunded")} ${money(b.refund_minor, b.currency, lang)}` : ""}</>} />
            ))}
          </div>
        )}
      </section>
      {data.questions.length > 0 && (
        <section className="stack">
          <h2>{t("earn.questions")}</h2>
          <div className="card list rows">
            {data.questions.map((q) => (
              <MoneyRow key={q.id} title={q.service_title} sub={[q.buyer_name, dateLong(q.answered_at, lang)].filter(Boolean).join(", ")}
                state={<span className="tiny muted">{t(`payout.${q.payout_status}`)}</span>} amount={money(q.provider_payable_minor, q.currency, lang)}
                note={t("earn.breakdown", { gross: money(q.gross_minor, q.currency, lang), fee: money(q.platform_fee_minor, q.currency, lang) })} />
            ))}
          </div>
        </section>
      )}
      <section className="stack">
        <h2>{t("earn.payouts")}</h2>
        {!data.payouts.length ? <p className="muted small">{t("earn.no_payouts")}</p> : (
          <div className="card list rows">
            {data.payouts.map((p) => <MoneyRow key={p.id} title={dateLong(p.created_at, lang)} sub={<span className="mono">{p.external_ref}</span>} amount={money(p.amount_minor, p.currency, lang)} state={<span className={`tag ${PAYOUT_TAG[p.status] ?? ""}`}>{t(`payout.${p.status}`)}</span>} />)}
          </div>
        )}
      </section>
    </div>
  );
}
