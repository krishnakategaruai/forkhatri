"use client";

// Activity: the one place for work in progress. [24 Dec 2026, owner: "he
// should not be thinking where can I find something"]
//
//   1. Needs you: only what waits for this member's answer, each with its
//      own verb. Nothing waiting is said too, never left blank.
//   2. Four places (My posts, Requests, Contracts, Saved), always in the same
//      spot with the same icon and colour. Profile no longer repeats them.
//   3. The lists. A post shows who applied; a row wears the icon of the card
//      it came from, so it is recognised before it is read.
// Data in, nothing out: every row is a link built from the host's routes.
import { useState } from "react";
import Link from "next/link";
import Scene from "@/app/components/art/Scene";
import { useTranslation } from "react-i18next";
import { ArrowRight, Bookmark, Briefcase, ChevronRight, FileText, Handshake, Inbox, Plus, Star, Store, UserRound, Users, type LucideIcon } from "lucide-react";
import type { ActivityItem, ActivityResponse } from "@/lib/sdk";
import { agoText } from "@/lib/ago";
import { useRoutes } from "@/app/host/HostProvider";
import type { VyaparRoutes } from "@/app/host/types";
import { TradeArt } from "@/app/components/art/Scene";
import { cardVisual, type Family, type IconArt } from "@/app/components/discover/trades";
import { Reveal } from "@/app/components/Motion";
import RollingNumber from "@/app/components/RollingNumber";

type Visual = { icon: LucideIcon; art?: IconArt; family: Family };
type ListKey = "posted" | "responded" | "saved" | "partnerships" | "recently_viewed" | "shared" | "completed";

const SHOW = 4;
/** Lists in the order they matter; the last ones are history. */
const LISTS: [ListKey, string][] = [
  ["posted", "groupPosted"],
  ["responded", "groupResponded"],
  ["saved", "groupSaved"],
  ["partnerships", "groupPartnerships"],
  ["recently_viewed", "groupRecentlyViewed"],
  ["shared", "groupShared"],
  ["completed", "groupCompleted"],
];

const applicantsHref = (id: string) => `/opportunities/${id}/applicants`;

function itemHref(routes: VyaparRoutes, item: ActivityItem): string {
  if (item.kind === "listing") return routes.listing(item.id);
  if (item.kind === "opportunity") return item.applicants ? applicantsHref(item.id) : routes.opportunity(item.id);
  if (item.kind === "enquiry") return routes.enquiry(item.id);
  return routes.partnership(item.id);
}

function itemVisual(item: ActivityItem): Visual {
  if (item.kind === "partnership") return { icon: Handshake, family: "plum" };
  if (item.type) return cardVisual(item.skills, item.type);
  if (item.kind_of_listing) return item.kind_of_listing === "business" ? { icon: Store, family: "indigo" } : { icon: UserRound, family: "teal" };
  return { icon: Inbox, family: "teal" };
}

const tone = (status: string | null) =>
  ["active", "active_unverified", "active_verified", "in_progress", "accepted"].includes(status ?? "") ? "live"
    : ["open", "awaiting_response", "pending", "pending_review", "submitted"].includes(status ?? "") ? "wait"
      : ["suspended", "restricted", "removed"].includes(status ?? "") ? "stop" : "over";

function Tile({ icon: Icon, art, family }: Visual) {
  return (
    <span className={`vy-trade-tile vy-trade-${family}`} aria-hidden="true">
      {art ? <TradeArt name={art} /> : <Icon size={22} strokeWidth={1.9} />}
    </span>
  );
}

function NeedsYou({ data }: { data: ActivityResponse }) {
  const { t } = useTranslation("activity");
  const routes = useRoutes();
  const w = data.waiting;
  const rows: { key: string; visual: Visual; text: string; detail?: string; action: string; href: string }[] = [
    ...data.posted.filter((p) => p.new_applicants).slice(0, 3).map((p) => ({
      key: p.id, visual: itemVisual(p), text: t("needs.applicants", { count: p.new_applicants ?? 0 }), detail: p.title, action: t("needs.seeThem"), href: applicantsHref(p.id),
    })),
    ...(w.requests ? [{ key: "requests", visual: { icon: Inbox, family: "teal" as const }, text: t("needs.requests", { count: w.requests }), action: t("needs.answer"), href: "/enquiries/mine" }] : []),
    ...(w.contracts ? [{ key: "contracts", visual: { icon: FileText, family: "indigo" as const }, text: t("needs.contracts", { count: w.contracts }), action: t("needs.open"), href: "/contracts" }] : []),
    ...(w.partnerships ? [{ key: "partners", visual: { icon: Handshake, family: "plum" as const }, text: t("needs.partnerships", { count: w.partnerships }), action: t("needs.answer"), href: "#partnerships" }] : []),
    ...data.to_review.slice(0, 2).map((r) => ({
      key: `review-${r.id}`, visual: { icon: Star, family: "amber" as const }, text: t("needs.review", { name: r.title || t("untitled") }), action: t("needs.write"), href: itemHref(routes, r),
    })),
  ];

  if (rows.length === 0)
    return (
      <p className="vy-act-clear">
        <Scene name="chai" />
        {t("needs.none")}
      </p>
    );

  return (
    <section className="vy-act-needs" aria-labelledby="needs-you">
      <h2 id="needs-you">
        {t("needs.title")}
        <span className="vy-act-count"><RollingNumber text={String(w.total)} /></span>
      </h2>
      {rows.map((r, i) => (
        <Reveal key={r.key} index={i}>
          <Link className="vy-act-need" href={r.href} transitionTypes={["vy-forward"]}>
            <Tile {...r.visual} />
            <span className="vy-act-text">
              <strong>{r.text}</strong>
              {r.detail && <small>{r.detail}</small>}
            </span>
            <span className="vy-act-go">
              {r.action}
              <ArrowRight size={16} strokeWidth={2.25} aria-hidden="true" />
            </span>
          </Link>
        </Reveal>
      ))}
    </section>
  );
}

function List({ id, label, items }: { id: ListKey; label: string; items: ActivityItem[] }) {
  const { t, i18n } = useTranslation("activity");
  const routes = useRoutes();
  const [all, setAll] = useState(false);
  const shown = all ? items : items.slice(0, SHOW);
  return (
    <section id={id} className="vy-act-section" aria-labelledby={`act-${id}`}>
      <div className="vy-act-head">
        <h2 id={`act-${id}`}>{t(label as "groupSaved")}</h2>
        {items.length > SHOW && (
          <button type="button" onClick={() => setAll((v) => !v)} aria-expanded={all}>
            {all ? t("showFewer") : t("seeAll", { count: items.length })}
          </button>
        )}
      </div>
      <div className="vy-card vy-act-list">
        {shown.map((item) => (
          <Link key={`${item.kind}-${item.id}`} className="vy-act-row" href={itemHref(routes, item)} transitionTypes={["vy-forward"]} data-over={tone(item.status) === "over" ? "" : undefined}>
            <Tile {...itemVisual(item)} />
            <span className="vy-act-text">
              <strong>{item.title || t("untitled")}</strong>
              <small>
                {item.status && id !== "recently_viewed" && (
                  <span className="vy-act-state" data-tone={tone(item.status)}>
                    {t(`status.${item.kind}.${item.status}` as "status.listing.draft", { defaultValue: item.status })}
                  </span>
                )}
                {item.at && <span>{agoText(item.at, i18n.language)}</span>}
              </small>
            </span>
            {id === "posted" ? (
              <span className="vy-act-people" data-new={item.new_applicants ? "" : undefined} data-none={item.applicants ? undefined : ""}>
                <Users size={16} strokeWidth={2} aria-hidden="true" />
                {item.applicants ? t("applied", { count: item.applicants }) : t("nobodyYet")}
              </span>
            ) : (
              <ChevronRight className="vy-act-chev" size={18} strokeWidth={2} aria-hidden="true" />
            )}
          </Link>
        ))}
      </div>
    </section>
  );
}

export default function ActivityView({ data, contracts, extrasSlot }: {
  data: ActivityResponse;
  /** Contracts still running, for its tile. */
  contracts: number;
  /** Saved searches. */
  extrasSlot?: React.ReactNode;
}) {
  const { t } = useTranslation(["activity", "common"]);
  const lists = LISTS.filter(([key]) => data[key].length > 0);
  const live = data.posted.filter((p) => tone(p.status) !== "over").length;
  const asked = data.responded.filter((r) => tone(r.status) !== "over").length + data.waiting.requests;
  const places: { key: string; href: string; icon: LucideIcon; family: Family; label: string; n: number; line: string }[] = [
    { key: "posts", href: data.posted.length ? "#posted" : "/opportunities/new", icon: Briefcase, family: "amber", label: t("activity:place.posts"), n: live, line: data.posted.length ? t("activity:place.postsLine") : t("activity:place.postsNone") },
    { key: "requests", href: "/enquiries/mine", icon: Inbox, family: "teal", label: t("activity:place.requests"), n: asked, line: t("activity:place.requestsLine") },
    { key: "contracts", href: "/contracts", icon: FileText, family: "indigo", label: t("activity:place.contracts"), n: contracts, line: t("activity:place.contractsLine") },
    { key: "saved", href: data.saved.length ? "#saved" : "/", icon: Bookmark, family: "plum", label: t("activity:place.saved"), n: data.saved.length, line: data.saved.length ? t("activity:place.savedLine") : t("activity:place.savedNone") },
  ];
  // The working lists on the left, history beside them on a wide screen.
  const main = lists.filter(([k]) => ["posted", "responded", "partnerships"].includes(k));
  const side = lists.filter(([k]) => !["posted", "responded", "partnerships"].includes(k));

  return (
    <div className="vy-act">
      <header className="vy-act-top">
        <h1>{t("activity:title")}</h1>
        <p>{t("activity:purpose")}</p>
      </header>

      <NeedsYou data={data} />

      <nav className="vy-act-places" aria-label={t("activity:place.label")}>
        {places.map((p, i) => (
          <Reveal key={p.key} index={i}>
            <Link href={p.href} className={`vy-act-place vy-trade-${p.family}`} transitionTypes={p.href.startsWith("#") ? undefined : ["vy-forward"]}>
              <span className="vy-act-place-top">
                <p.icon size={24} strokeWidth={1.9} aria-hidden="true" />
                {p.n > 0 && <b><RollingNumber text={String(p.n)} /></b>}
              </span>
              <strong>{p.label}</strong>
              <small>{p.line}</small>
            </Link>
          </Reveal>
        ))}
      </nav>

      {lists.length === 0 && (
        <div className="vy-act-start">
          <p>{t("activity:startLine")}</p>
          <div className="vy-row" style={{ gap: 8, flexWrap: "wrap" }}>
            <Link className="vy-btn vy-btn-primary" href="/">{t("activity:startFind")}</Link>
            <Link className="vy-btn vy-btn-secondary" href="/opportunities/new"><Plus size={18} aria-hidden="true" />{t("activity:startPost")}</Link>
          </div>
        </div>
      )}

      <div className="vy-act-cols" data-one={main.length === 0 || (side.length === 0 && !extrasSlot) ? "" : undefined}>
        {main.length > 0 && <div>{main.map(([k, l]) => <List key={k} id={k} label={l} items={data[k]} />)}</div>}
        {(side.length > 0 || extrasSlot) && <div>{extrasSlot}{side.map(([k, l]) => <List key={k} id={k} label={l} items={data[k]} />)}</div>}
      </div>
    </div>
  );
}
