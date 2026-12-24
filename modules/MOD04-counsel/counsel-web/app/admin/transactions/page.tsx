"use client";

import { useTranslation } from "react-i18next";
import { MoneyRow } from "@/components/MoneyRow";
import { api } from "@/lib/api";
import { dateTime, money } from "@/lib/format";
import { Empty, Pending, StatusTag, useAsync } from "@/components/ui";

type Tx = { id: string; service_title: string; provider_name: string; seeker_name: string; starts_at: string; status: string; gross_minor: number; platform_fee_minor: number; refund_minor: number; provider_payable_minor: number; payout_status: string; currency: string };

export default function AdminTransactions() {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const { data, error, reload } = useAsync(() => api<Tx[]>("/admin/transactions"), []);
  if (!data) return <Pending error={error} onRetry={() => void reload()} h={60} n={4} />;
  if (!data.length) return <Empty title={t("earn.none")} />;
  return (
    <div className="card list rows">
      {data.map((b) => (
        <MoneyRow key={b.id} href={`/bookings/${b.id}`} title={b.service_title} sub={<>{b.seeker_name} → {b.provider_name}, {dateTime(b.starts_at, lang)}</>}
          state={<><StatusTag status={b.status} />{b.payout_status !== "none" && <span className="tiny muted">{t(`payout.${b.payout_status}`)}</span>}</>}
          amount={money(b.gross_minor, b.currency, lang)}
          note={<>{t("admin.fee")} {money(b.platform_fee_minor, b.currency, lang)}{b.refund_minor ? `, ${t("booking.refunded")} ${money(b.refund_minor, b.currency, lang)}` : ""}</>} />
      ))}
    </div>
  );
}
