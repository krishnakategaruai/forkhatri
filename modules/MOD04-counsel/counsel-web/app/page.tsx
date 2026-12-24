"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { ArrowRight, CalendarCheck, Search, Sparkles, Video } from "lucide-react";
import { api, type Booking, type Card, type Expertise } from "@/lib/api";
import { ProviderCard } from "@/components/ProviderCard";
import { AreaIcon, areaHue } from "@/components/AreaIcon";
import { Avatar, MovingAvatar, Pending, Skeleton, useAsync, useNow } from "@/components/ui";
import { Countdown } from "@/components/motion";
import { rememberCard } from "@/lib/preview";
import { canJoin } from "@/lib/booking";
import { useIdentity } from "@/lib/identity";

type Home = { featured: Card[]; recent: Card[]; areas: Expertise[] };

/** Decoration in the hero: real consultants, floating, with the questions people bring them. */
function PeopleOrbit({ people, asks }: { people: Card[]; asks: string[] }) {
  return (
    <div className="orbit" aria-hidden>
      <i className="ring" /><i className="ring r2" />
      {people.slice(0, 5).map((c, i) => <span key={c.id} className={`orbit-p p${i}`}><Avatar name={c.name} url={c.photo_url} size={i === 0 ? 104 : 66} /></span>)}
      {people.length > 0 && asks.map((x, i) => <span key={x} className={`ask a${i}`}>{x}</span>)}
    </div>
  );
}

/** The next consultation, counting down. */
function NextUp({ count }: { count: number }) {
  const { t } = useTranslation();
  const now = useNow(15000);
  const { data } = useAsync(() => api<Booking[]>("/bookings?scope=upcoming"), []);
  const next = [...(data ?? [])].filter((b) => b.status !== "pending_payment" && new Date(b.ends_at).getTime() > now).sort((a, b) => a.starts_at.localeCompare(b.starts_at))[0];
  const other = next && (next.role === "seeker" ? next.provider_name : next.seeker_name);
  return (
    <section className="card card-pad next-up">
      <Link href="/bookings" className="next-all"><span className="eyebrow"><CalendarCheck size={14} aria-hidden />{t("home.upcoming", { count })}</span><ArrowRight size={18} className="go" aria-hidden /></Link>
      {next && other && (
        <Link href={canJoin(next, now) ? `/room/${next.id}` : `/bookings/${next.id}`} transitionTypes={["forward"]} className="next-main step-in">
          <Avatar name={other} url={next.role === "seeker" ? next.provider_photo : null} size={52} />
          <span className="grow"><span className="serif next-title">{next.service_title}</span><span className="small">{next.role === "seeker" ? t("bookings.with", { name: other }) : t("bookings.booked_by", { name: other })}</span></span>
          {canJoin(next, now) ? <span className="btn btn-primary btn-sm"><Video size={15} aria-hidden />{t("bookings.card.join")}</span> : <Countdown to={next.starts_at} />}
        </Link>
      )}
    </section>
  );
}

/** Someone consulted before, face first. */
function Face({ c }: { c: Card }) {
  const [leaving, setLeaving] = useState(false);
  const area = c.expertise.find((e) => e.primary) ?? c.expertise[0];
  return <Link href={`/p/${c.id}`} transitionTypes={["forward"]} onClick={() => { rememberCard(c); setLeaving(true); }} className={`face ${areaHue(area?.id)}`}><MovingAvatar person={c.id} on={leaving} name={c.name} url={c.photo_url} size={68} /><span className="strong">{c.name}</span>{area && <span className="tiny muted">{area.name}</span>}</Link>;
}

/** Types the examples into the empty search box, one after another. Still under reduced motion. */
function useTypedExamples(examples: string[], fallback: string, paused: boolean): string {
  const [text, setText] = useState(fallback);
  const key = examples.join("|");
  useEffect(() => {
    if (paused || window.matchMedia("(prefers-reduced-motion: reduce)").matches) { setText(fallback); return; }
    const list = key.split("|").map((x) => [...new Intl.Segmenter().segment(x)].map((g) => g.segment));   // whole letters, also in Indian scripts
    let i = 0, n = 0, hold = 30;
    const h = window.setInterval(() => {
      if (document.hidden) return;
      if (hold > 0) { hold -= 1; return; }
      n += 1;
      setText(list[i].slice(0, n).join(""));
      if (n >= list[i].length) { i = (i + 1) % list.length; n = 0; hold = 34; }
    }, 65);
    return () => window.clearInterval(h);
  }, [key, fallback, paused]);
  return text;
}

export default function HomePage() {
  const { t } = useTranslation();
  const router = useRouter();
  const { me } = useIdentity();
  const [q, setQ] = useState("");
  const [feePct, setFeePct] = useState<number | string>("");
  useEffect(() => { api<{ percent: number }>("/provide/fee").then((r) => setFeePct(r.percent)).catch(() => {}); }, []);
  const { data, error, reload } = useAsync(() => api<Home>("/home"), []);

  const examples = [t("home.ex1"), t("home.ex2"), t("home.ex3")];
  const typed = useTypedExamples(examples, t("home.placeholder"), q !== "");

  const go = (e: React.FormEvent) => {
    e.preventDefault();
    const text = q.trim();
    router.push(text ? `/discover?need=${encodeURIComponent(text)}` : "/discover");
  };

  return (
    <div className="wrap page stack-lg">
      <section className="hero">
        <div className="aurora" aria-hidden><i /><i /><i /></div>
        <div className="stack hero-copy">
        <span className="eyebrow">{t("home.eyebrow")}</span>
        <h1 className="words">{t("home.title").split(" ").map((w, i) => <span key={i} style={{ animationDelay: `${0.05 + i * 0.07}s` }}>{w} </span>)}</h1>
        <p className="lede">{t("home.lede")}</p>
        <form className="search search-lg" onSubmit={go} style={{ marginTop: 16, maxWidth: 720 }}>
          <Search size={20} className="muted" />
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={typed} aria-label={t("home.placeholder")} />
          <button className="btn btn-primary" type="submit" aria-label={t("home.find")}><Sparkles size={16} /><span className="hide-sm">{t("home.find")}</span></button>
        </form>
        <div className="hero-try tiny muted">
          <span>{t("home.try")}</span>
          {examples.map((ex) => (
            <button key={ex} className="chip" type="button" onClick={() => router.push(`/discover?need=${encodeURIComponent(ex)}`)}>{ex}</button>
          ))}
        </div>
        </div>
        <PeopleOrbit people={data?.featured ?? []} asks={examples} />
      </section>

      {me?.upcoming ? <NextUp count={me.upcoming} /> : null}

      <section>
        <div className="section-title">
          <h2>{t("home.areas")}</h2>
          <Link href="/discover" className="link small">{t("home.all_areas")}</Link>
        </div>
        {!data ? <Pending error={error} onRetry={() => void reload()} h={70} n={2} /> : (
          <div className="areas">
            {data?.areas.map((a) => (
              <Link key={a.id} href={`/discover?area=${a.id}`} transitionTypes={["forward"]} className={`area ${areaHue(a.id)}`}>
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
          <div className="faces">
            {data.recent.map((c) => <Face key={c.id} c={c} />)}
          </div>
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
