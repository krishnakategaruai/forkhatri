"use client";

// The chosen post, beside the list: everything needed to decide, and the
// action itself. Data and rules are the same hooks the full page uses.
import { useState } from "react";
import Link from "next/link";
import { useTranslation } from "react-i18next";
import { ArrowUpRight, Bookmark, Check } from "lucide-react";
import { CurrencyScope } from "@/lib/account";
import { useRoutes } from "@/app/host/HostProvider";
import { useMyResponse } from "@/app/hooks/hiring";
import { structuredFacts, type T as LabelT } from "@/app/components/composer/labels";
import { useOpportunityDetailController } from "@/app/components/opportunity/useOpportunityDetailController";
import ApplyConfirm from "@/app/components/respond/ApplyConfirm";
import Sheet from "@/app/components/respond/Sheet";
import { SharedHoursBand } from "./SharedHours";

export default function PostPreview({ id }: { id: string }) {
  const { t, i18n } = useTranslation(["lc", "opportunities", "hiring", "common"]);
  const routes = useRoutes();
  const { opportunity: opp, error, busy, notice, actions } = useOpportunityDetailController(id);
  const mine = useMyResponse(id, !!opp && !opp.is_poster);
  const [applying, setApplying] = useState(false);

  if (error) return <p className="lc-preview-empty">{error}</p>;
  if (!opp) return <div className="lc-preview-skel" aria-busy="true"><i /><i /><i /><i /></div>;

  const facts = structuredFacts(t as LabelT, opp.type, opp.structured, i18n.language);
  const pay = opp.compensation_label ?? opp.compensation;
  const where = [opp.location, opp.work_mode ? t(`opportunities:workMode.${opp.work_mode}`) : null].filter(Boolean).join(", ");
  const external = opp.source_segment === "public" && opp.source_url;

  return (
    <CurrencyScope currency={opp.currency}>
      <article className="lc-preview">
        <header>
          <span className="lc-row-kind" data-kind={opp.type}>{t(`opportunities:type.${opp.type}`)}</span>
          <h2>{opp.title}</h2>
          <p className="lc-preview-by">{[opp.submitter_name, where].filter(Boolean).join(" · ")}</p>
        </header>

        <div className="lc-preview-act">
          {pay && <strong className="lc-preview-pay">{pay}</strong>}
          <div>
            {opp.is_poster ? (
              <Link className="vy-btn vy-btn-primary" href={routes.opportunity(id)}>{t("lc:preview.manage")}</Link>
            ) : mine.data ? (
              <Link className="vy-btn vy-btn-secondary" href={routes.enquiry(mine.data.id)}><Check size={18} aria-hidden="true" /> {t("hiring:apply.appliedOpen")}</Link>
            ) : external ? (
              <a className="vy-btn vy-btn-primary" href={opp.source_url!} target="_blank" rel="noopener noreferrer" onClick={actions.onExternalOpen}>{t("lc:preview.openSource")}</a>
            ) : opp.type === "employment" ? (
              <button type="button" className="vy-btn vy-btn-primary" onClick={() => setApplying(true)}>{t("hiring:apply.apply")}</button>
            ) : (
              <Link className="vy-btn vy-btn-primary" href={routes.enquireOpportunity(id)}>{t(opp.type === "freelance" ? "lc:preview.propose" : "lc:preview.contact")}</Link>
            )}
            {!opp.is_poster && (
              <button type="button" className="vy-btn vy-btn-secondary" aria-pressed={opp.saved} disabled={busy} onClick={actions.onToggleSave}>
                <Bookmark size={18} fill={opp.saved ? "currentColor" : "none"} aria-hidden="true" /> {t(opp.saved ? "lc:preview.saved" : "lc:preview.save")}
              </button>
            )}
          </div>
        </div>
        {notice && <p role="status" className="vy-muted">{notice}</p>}

        {!opp.is_poster && <SharedHoursBand zone={opp.poster_timezone} name={opp.submitter_name ?? null} />}

        {opp.description && <p className="lc-preview-text">{opp.description}</p>}
        {opp.requirements && <p className="lc-preview-text">{opp.requirements}</p>}

        {(opp.capability_labels?.length ?? 0) > 0 && (
          <section>
            <h3>{t("lc:preview.skills")}</h3>
            <ul className="lc-skills">
              {opp.capability_labels!.map((label, i) => (
                <li key={label} data-have={opp.capability_match?.[i] || undefined}>
                  {opp.capability_match?.[i] && <Check size={14} strokeWidth={2.6} aria-label={t("lc:preview.youHave")} />}
                  {label}
                </li>
              ))}
            </ul>
          </section>
        )}
        {facts.length > 0 && (
          <dl className="lc-facts">
            {facts.map((f) => <div key={f.key}><dt>{f.label}</dt><dd>{f.value}</dd></div>)}
          </dl>
        )}
        <Link className="lc-preview-more" href={routes.opportunity(id)}>{t("lc:preview.full")} <ArrowUpRight size={16} aria-hidden="true" /></Link>

        {applying && (
          <Sheet title={t("hiring:apply.sheetTitle")} onClose={() => setApplying(false)}>
            <ApplyConfirm target={{ id: opp.id, title: opp.title, pay, location: opp.location }} onDone={() => void mine.refresh()} />
          </Sheet>
        )}
      </article>
    </CurrencyScope>
  );
}
