"use client";

// [FR78, owner 2026-12-09] Post credits: how many posts are left and where they
// come from, packs to buy, and drafts waiting to be published. The full price,
// GST and terms are on screen before the one Pay button (FR54).
import { useEffect, useState } from "react";
import Stamp from "@/app/components/Stamp";
import { withBasePath } from "@/lib/base-path";
import RollingNumber from "@/app/components/RollingNumber";
import Link from "next/link";
import { useTranslation } from "react-i18next";
import type { Opportunity } from "@/lib/sdk";
import { useSdk } from "@/lib/sdk/react";
import Screen from "@/app/components/Screen";
import { SkeletonGrid } from "@/app/components/States";
import PageHeader from "@/app/components/account/PageHeader";
import { useRoutes } from "@/app/host/HostProvider";
import { useResource } from "@/app/hooks/useResource";
import { useMyProfile } from "@/app/components/account/useMyProfile";
import { api } from "@/lib/api";
import { errorText } from "@/app/hooks/trade";
import { formatDateIN, formatPaise } from "@/lib/money";
import "@/app/styles/account-2026.css";

const CREDITS_BEFORE = "vy-credits-before";

export default function CreditsPage() {
  const { t, i18n } = useTranslation(["commercial", "common"]);
  const sdk = useSdk();
  const routes = useRoutes();
  const credits = useResource(() => sdk.commercial.postCredits(), [sdk]);
  const drafts = useResource<Opportunity[]>(() => sdk.opportunities.mine().then((r) => r.filter((o) => o.state === "draft").slice(0, 3)), [sdk], { fallback: [] });
  const workspaces = useResource<{ listing_id: string }[]>(() => sdk.workspace.mine(), [sdk], { fallback: [] });
  // [V-1, owner 2026-12-09] One page for posts, plan and promotions.
  const me = useMyProfile().data;
  const noPromotion = !!me?.profession?.restricted && !me.profession.allow_promotion;
  const promotions = useResource<{ id: string; target_title: string | null; state: string; ends_at: string | null }[]>(
    () => api.get<{ id: string; target_title: string | null; state: string; ends_at: string | null }[]>("/v1/promotions/mine"),
    [],
    { fallback: [] },
  );
  const running = (promotions.data ?? []).filter((p) => p.state === "active");
  const [chosen, setChosen] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const d = credits.data;
  const money = (p: number) => formatPaise(p, i18n.language);
  const pack = d?.packs.find((p) => p.id === chosen) ?? d?.packs[0];
  const home = workspaces.data?.[0]?.listing_id;

  // [Motion 2026-12-21, KKAI motion §1 "reward", rare] Back from a paid
  // checkout (?result=succeeded): the PAID stamp presses on and "posts left"
  // rolls up from what it was before paying to what it is now. The count
  // from before is kept for this tab only, just for this moment.
  const [paidFrom, setPaidFrom] = useState<number | null | undefined>(undefined);
  const [rolled, setRolled] = useState(false);
  useEffect(() => {
    if (new URLSearchParams(window.location.search).get("result") !== "succeeded") return;
    const raw = window.sessionStorage.getItem(CREDITS_BEFORE);
    window.sessionStorage.removeItem(CREDITS_BEFORE);
    window.history.replaceState(window.history.state, "", withBasePath("/credits"));
    const before = raw === null ? NaN : Number(raw);
    // eslint-disable-next-line react-hooks/set-state-in-effect -- the page address is only readable after it mounts
    setPaidFrom(Number.isFinite(before) ? before : null);
    const id = window.setTimeout(() => setRolled(true), 520);
    return () => window.clearTimeout(id);
  }, []);
  const shownLeft = d && paidFrom !== undefined && paidFrom !== null && !rolled ? paidFrom : d?.left ?? 0;

  async function pay() {
    if (!pack) return;
    setBusy(true);
    setError(null);
    try {
      const r = await sdk.commercial.buyPostCredits(pack.id);
      if (r.checkout_url) {
        if (d?.enabled) window.sessionStorage.setItem(CREDITS_BEFORE, String(d.left));
        window.location.assign(r.checkout_url);
        return;
      }
      setError(t("commercial:promotion.resultUnavailable"));
    } catch (e) {
      setError(errorText(e, t("common:state.actionFailed")));
    }
    setBusy(false);
  }

  return (
    <Screen>
      <PageHeader title={t("commercial:credits.title")} purpose={t("commercial:credits.purpose")} backHref="/profile" backLabel={t("common:nav.profile")} />
      {!d ? (
        credits.error ? <p className="vy-error" role="alert">{errorText(credits.error, t("common:state.somethingWentWrong"))}</p> : <SkeletonGrid count={2} grid={false} />
      ) : (
        <div className="vy-stack" style={{ gap: 16 }}>
          {paidFrom !== undefined && (
            <div className="vy-card vy-paid-moment" role="status">
              <Stamp word="paid" size={56} />
              <span className="vy-stack" style={{ gap: 2 }}>
                <strong>{t("commercial:credits.added")}</strong>
                <span className="vy-muted">{t("commercial:credits.addedBody")}</span>
              </span>
            </div>
          )}
          <section className="vy-card vy-acct-card" style={{ gap: 10 }}>
            <h2 className="vy-card-title" role="status">{d.enabled ? <RollingNumber text={t("commercial:credits.left", { count: shownLeft })} /> : t("commercial:credits.off")}</h2>
            {d.enabled &&
              d.sources.map((s) => (
                <p key={s.source} className="vy-muted">
                  {t(`commercial:credits.source.${s.source}`, { left: s.left, granted: s.granted, date: s.resets_at ? formatDateIN(s.resets_at, i18n.language) : "" })}
                </p>
              ))}
          </section>

          {d.plan && (
            <section className="vy-card vy-acct-card" style={{ gap: 6 }}>
              <h2 className="vy-card-title">{t("commercial:credits.plan.title")}</h2>
              <p className="vy-muted">
                {d.plan.renews_at
                  ? t(d.plan.cancel_at_period_end ? "commercial:credits.plan.endsOn" : "commercial:credits.plan.renews", { name: d.plan.name, date: formatDateIN(d.plan.renews_at, i18n.language) })
                  : d.plan.name}
              </p>
              <Link className="vy-link-btn" href={routes.workspace(d.plan.listing_id)}>{t("commercial:credits.seePlan")}</Link>
            </section>
          )}

          {!noPromotion && (
            <section className="vy-card vy-acct-card" style={{ gap: 6 }}>
              <h2 className="vy-card-title">{t("commercial:credits.promo.title")}</h2>
              {d.included_boost && (
                <p className="vy-muted">
                  {t("commercial:credits.promo.included", { left: d.included_boost.left, granted: d.included_boost.granted, date: d.included_boost.resets_at ? formatDateIN(d.included_boost.resets_at, i18n.language) : "" })}
                </p>
              )}
              {running.length > 0 ? (
                running.map((p) => (
                  <Link key={p.id} className="vy-link-btn" href={`/promotions/${p.id}`}>
                    {p.target_title ?? t("commercial:promotion.target")}
                    {p.ends_at ? ` · ${t("commercial:list.endsOn", { date: formatDateIN(p.ends_at, i18n.language) })}` : ""}
                  </Link>
                ))
              ) : (
                <p className="vy-muted">{t("commercial:credits.promo.none")}</p>
              )}
              <Link className="vy-link-btn" href="/promotions">{t("commercial:credits.promo.all")}</Link>
            </section>
          )}

          {d.left > 0 && (drafts.data?.length ?? 0) > 0 && (
            <section className="vy-card vy-acct-card" style={{ gap: 10 }}>
              <h2 className="vy-card-title">{t("commercial:credits.drafts")}</h2>
              {drafts.data!.map((o) => (
                <Link key={o.id} className="vy-link-btn" href={`/opportunities/${o.id}`}>{o.title}</Link>
              ))}
            </section>
          )}

          {d.enabled && pack && (
            <section className="vy-card vy-acct-card" style={{ gap: 12 }}>
              <h2 className="vy-card-title">{t("commercial:credits.buy")}</h2>
              <div className="vy-stack" style={{ gap: 4 }} role="radiogroup" aria-label={t("commercial:credits.buy")}>
                {d.packs.map((p) => (
                  <label key={p.id} className="vy-toggle-row" style={{ minHeight: 44 }}>
                    <span className="vy-row" style={{ gap: 10 }}>
                      <input type="radio" name="pack" checked={p.id === pack.id} onChange={() => setChosen(p.id)} />
                      {t("commercial:credits.pack", { count: p.credits })}
                    </span>
                    <span className="vy-num vy-price">{money(p.price_paise)}</span>
                  </label>
                ))}
              </div>
              <p className="vy-muted">{t("commercial:credits.gst", { tax: money(pack.tax_paise), total: money(pack.total_paise) })}</p>
              <p className="vy-muted">{t("commercial:credits.terms")}</p>
              {error && <p className="vy-error" role="alert">{error}</p>}
              <button type="button" className="vy-btn vy-btn-primary" disabled={busy} onClick={() => void pay()}>
                {busy ? t("commercial:disclosure.redirecting") : t("commercial:disclosure.confirmPay", { amount: money(pack.total_paise) })}
              </button>
              {d.plan_credits && !d.sources.some((s) => s.source === "plan") && (
                <p className="vy-muted">
                  {t("commercial:credits.planHint", { count: d.plan_credits })}{" "}
                  {home && <Link className="vy-link-btn" href={routes.workspace(home)}>{t("commercial:credits.seePlan")}</Link>}
                </p>
              )}
            </section>
          )}
        </div>
      )}
    </Screen>
  );
}
