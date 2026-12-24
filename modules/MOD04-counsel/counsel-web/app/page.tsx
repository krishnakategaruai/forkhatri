"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { ArrowRight, CalendarCheck, Search, Sparkles } from "lucide-react";
import { api, type Card, type Expertise } from "@/lib/api";
import { ProviderCard } from "@/components/ProviderCard";
import { AreaIcon } from "@/components/AreaIcon";
import { Avatar, Pending, Skeleton, useAsync } from "@/components/ui";
import { useIdentity } from "@/lib/identity";

type Home = { featured: Card[]; recent: Card[]; areas: Expertise[] };

/** Decoration beside the headline on wide screens: two circles meeting, with real consultants on them. */
function PeopleOrbit({ people }: { people: Card[] }) {
  return (
    <div className="orbit" aria-hidden>
      <svg viewBox="0 0 400 320" fill="none">
        <circle cx="150" cy="160" r="118" pathLength={1} /><circle cx="250" cy="160" r="118" pathLength={1} />
        <path d="M200 53.1a118 118 0 0 1 0 213.8a118 118 0 0 1 0-213.8Z" />
      </svg>
      {people.slice(0, 5).map((c, i) => <span key={c.id} className={`orbit-p p${i}`}><Avatar name={c.name} url={c.photo_url} size={i === 0 ? 92 : 60} /></span>)}
    </div>
  );
}

export default function HomePage() {
  const { t } = useTranslation();
  const router = useRouter();
  const { me } = useIdentity();
  const [q, setQ] = useState("");
  const [feePct, setFeePct] = useState<number | string>("");
  useEffect(() => { api<{ percent: number }>("/provide/fee").then((r) => setFeePct(r.percent)).catch(() => {}); }, []);
  const { data, error, reload } = useAsync(() => api<Home>("/home"), []);

  const go = (e: React.FormEvent) => {
    e.preventDefault();
    const text = q.trim();
    router.push(text ? `/discover?need=${encodeURIComponent(text)}` : "/discover");
  };

  return (
    <div className="wrap page stack-lg">
      <section className="hero">
        <div className="stack hero-copy">
        <span className="eyebrow">{t("home.eyebrow")}</span>
        <h1>{t("home.title")}</h1>
        <p className="lede">{t("home.lede")}</p>
        <form className="search search-lg" onSubmit={go} style={{ marginTop: 16, maxWidth: 720 }}>
          <Search size={20} className="muted" />
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("home.placeholder")} aria-label={t("home.placeholder")} />
          <button className="btn btn-primary" type="submit" aria-label={t("home.find")}><Sparkles size={16} /><span className="hide-sm">{t("home.find")}</span></button>
        </form>
        <div className="hero-try tiny muted">
          <span>{t("home.try")}</span>
          {[t("home.ex1"), t("home.ex2"), t("home.ex3")].map((ex) => (
            <button key={ex} className="chip" type="button" onClick={() => router.push(`/discover?need=${encodeURIComponent(ex)}`)}>{ex}</button>
          ))}
        </div>
        </div>
        <PeopleOrbit people={data?.featured ?? []} />
      </section>

      {me?.upcoming ? (
        <Link href="/bookings" className="card card-pad next-up">
          <span className="tile-icon"><CalendarCheck size={20} strokeWidth={1.6} aria-hidden /></span>
          <div className="grow">
            <div className="eyebrow">{t("home.upcoming_eyebrow")}</div>
            <div className="serif" style={{ fontSize: "1.2rem" }}>{t("home.upcoming", { count: me.upcoming })}</div>
          </div>
          <ArrowRight size={20} className="go" aria-hidden />
        </Link>
      ) : null}

      <section>
        <div className="section-title">
          <h2>{t("home.areas")}</h2>
          <Link href="/discover" className="link small">{t("home.all_areas")}</Link>
        </div>
        {!data ? <Pending error={error} onRetry={() => void reload()} h={70} n={2} /> : (
          <div className="areas">
            {data?.areas.map((a) => (
              <Link key={a.id} href={`/discover?area=${a.id}`} className="area">
                <span className="tile-icon"><AreaIcon id={a.id} /></span>
                <span className="area-text"><span className="n">{a.name}</span><span className="c">{t("home.n_people", { count: a.providers })}</span></span>
              </Link>
            ))}
          </div>
        )}
      </section>

      {data?.recent && data.recent.length > 0 && (
        <section>
          <div className="section-title"><h2>{t("home.recent")}</h2></div>
          <div className="grid grid-2">{data.recent.map((c) => <ProviderCard key={c.id} c={c} />)}</div>
        </section>
      )}

      <section>
        <div className="section-title">
          <h2>{t("home.trusted")}</h2>
          <Link href="/discover" className="link small">{t("home.see_all")}</Link>
        </div>
        {!data ? (error ? null : <Skeleton h={150} n={3} />) : <div className="grid grid-2">{data?.featured.map((c) => <ProviderCard key={c.id} c={c} />)}</div>}
      </section>

      <section className="invite">
        <div className="stack" style={{ gap: 4 }}>
          <h3>{t("home.provide_title")}</h3>
          <p className="muted small">{t("home.provide_body", { pct: feePct })}</p>
        </div>
        <Link href="/provide" className="btn btn-primary">{t("home.provide_cta")}</Link>
      </section>
    </div>
  );
}
