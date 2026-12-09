"use client";

// Home. Search, then the first question a worldwide app raises (near me,
// remote, or anywhere), then posts on the left and the chosen post on the right.
import { useState } from "react";
import Link from "next/link";
import { useTranslation } from "react-i18next";
import { Search } from "lucide-react";
import type { FeedFilterValues, ResultsResponse } from "@/lib/sdk";
import DiscoverFilterBar from "@/app/components/discover/DiscoverFilterBar";
import { SortSelect } from "@/app/components/discover/ResultsHeader";
import SaveSearch from "@/app/components/discover/SaveSearch";
import PostPreview from "./PostPreview";
import PostRow from "./PostRow";

type Scope = "anywhere" | "near" | "remote";
const NEAR_KM = 50;

function scopeOf(f: FeedFilterValues): Scope {
  return f.radius_km ? "near" : f.work_mode === "remote" ? "remote" : "anywhere";
}

function withScope(f: FeedFilterValues, s: Scope): FeedFilterValues {
  return { ...f, radius_km: s === "near" ? NEAR_KM : null, work_mode: s === "remote" ? "remote" : s === "near" ? "on_site" : null };
}

export default function Browse({ filters: f, results, failed, searchName, aside, onChange, onRetry }: {
  filters: FeedFilterValues;
  results: ResultsResponse | null;
  failed: boolean;
  searchName: string;
  aside?: React.ReactNode;
  onChange: (next: FeedFilterValues) => void;
  onRetry: () => void;
}) {
  const { t } = useTranslation("lc");
  const [text, setText] = useState(f.q ?? "");
  const [shownFor, setShownFor] = useState(f.q ?? "");
  const [picked, setPicked] = useState<string | null>(null);
  if ((f.q ?? "") !== shownFor) {
    // the address changed (back, a shared link): the field follows it
    setShownFor(f.q ?? "");
    setText(f.q ?? "");
  }
  const items = results?.items ?? null;
  const current = items?.find((i) => i.id === picked) ?? items?.[0] ?? null;
  const scope = scopeOf(f);
  const narrowed = !!(f.q || f.skills?.length || f.types?.length || f.pay_min_paise || f.posted_within || f.verified_only || f.shift || f.experience);

  return (
    <main className="lc-browse">
      <section className="lc-find">
        <h1>{t("home.title")}</h1>
        <form
          role="search"
          className="lc-search"
          onSubmit={(e) => {
            e.preventDefault();
            onChange({ ...f, q: text.trim() || null });
          }}
        >
          <Search size={20} aria-hidden="true" />
          <input type="search" enterKeyHint="search" value={text} onChange={(e) => setText(e.target.value)} placeholder={t("home.placeholder")} aria-label={t("home.search")} />
          <button className="vy-btn vy-btn-primary">{t("home.search")}</button>
        </form>
        <div className="lc-scope" role="group" aria-label={t("home.where")}>
          {(["anywhere", "remote", "near"] as const).map((s) => (
            <button key={s} type="button" aria-pressed={scope === s} onClick={() => onChange(withScope(f, s))}>
              {s === "near" && results?.near_label ? t("home.nearPlace", { place: results.near_label }) : t(`home.${s}`)}
            </button>
          ))}
        </div>
      </section>

      {aside}

      <div className="lc-bar">
        <DiscoverFilterBar filters={f} onChange={onChange} />
        <SortSelect value={String(f.sort ?? "relevance")} onChange={(sort) => onChange({ ...f, sort })} />
      </div>

      {failed && !items ? (
        <div className="lc-none" role="alert">
          <h2>{t("home.failed")}</h2>
          <button type="button" className="vy-btn vy-btn-secondary" onClick={onRetry}>{t("auth.retry")}</button>
        </div>
      ) : !items ? (
        <div className="lc-split" aria-busy="true">
          <ul className="lc-list">{[0, 1, 2, 3, 4].map((i) => <li key={i} className="lc-row lc-row-skel"><i /><i /></li>)}</ul>
        </div>
      ) : items.length === 0 ? (
        <div className="lc-none">
          <h2>{t("home.none")}</h2>
          <p>{t(scope === "near" ? "home.noneNear" : "home.noneBody")}</p>
          <div>
            {(scope !== "anywhere" || narrowed) && (
              <button type="button" className="vy-btn vy-btn-primary" onClick={() => onChange({ skills: [], types: [], sort: "relevance" })}>{t("home.showAll")}</button>
            )}
            <Link className="vy-btn vy-btn-secondary" href="/post">{t("nav.post")}</Link>
          </div>
        </div>
      ) : (
        <div className="lc-split">
          <section aria-label={t("home.results")}>
            <p className="lc-count" role="status">{t("home.count", { count: results!.total })}</p>
            <ul className="lc-list">
              {items.map((i) => <PostRow key={i.id} item={i} selected={i.id === current?.id} onSelect={() => setPicked(i.id)} />)}
            </ul>
            {narrowed && <SaveSearch value={f} name={searchName} />}
          </section>
          <aside className="lc-pane" aria-label={t("home.chosen")}>{current && <PostPreview key={current.id} id={current.id} />}</aside>
        </div>
      )}
    </main>
  );
}
