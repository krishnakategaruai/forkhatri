"use client";

// [FR74, owner 2026-12-09: "an urgent electrician for my house can't wait for
// posting and booking"] Pick the trade, see who is near and taking calls now,
// and call. Two choices, no form. The place is the member's own area until
// they change it. A number arrives only after a tap, which is recorded so the
// worker's daily limit and call hours hold.
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useTranslation } from "react-i18next";
import { BadgeCheck, MapPin, Phone } from "lucide-react";
import type { ContactChannel, DirectAllowance, DirectContact, NearbyWorker, NearbyWorkers } from "@/lib/sdk";
import { useSdk } from "@/lib/sdk/react";
import Screen from "@/app/components/Screen";
import Icon from "@/app/components/Icon";
import { SkeletonGrid } from "@/app/components/States";
import PageHeader from "@/app/components/account/PageHeader";
import LocalityField from "@/app/components/account/LocalityField";
import AcceptancePrompt, { acceptanceKind, type LegalKind } from "@/app/components/respond/AcceptancePrompt";
import { TradeArt } from "@/app/components/art/Scene";
import { specialtyVisual } from "@/app/components/discover/trades";
import { useTaxonomyTree } from "@/app/hooks/hiring";
import { errorText } from "@/app/hooks/trade";
import { openContactNow } from "@/lib/contactTap";
import "@/app/styles/account-2026.css";
import "@/app/styles/start-2026.css";

const QUICK = ["electrical", "plumbing", "ac_technician", "carpenter", "mechanic", "driver", "cook", "nurse"];

export default function HelpNowPage() {
  const { t, i18n } = useTranslation(["contact", "common", "reviews"]);
  const sdk = useSdk();
  const tree = useTaxonomyTree();
  const [skill, setSkill] = useState("");
  const [place, setPlace] = useState("");
  const [coords, setCoords] = useState<{ lat: number; lng: number } | null>(null);
  const [editPlace, setEditPlace] = useState(false);
  const [data, setData] = useState<NearbyWorkers | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [allowance, setAllowance] = useState<DirectAllowance | null>(null);

  // After a trade is picked, the people are what matters: bring them into view.
  const results = useRef<HTMLElement>(null);
  const shownSkill = data?.skill;
  useEffect(() => {
    if (shownSkill) results.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [shownSkill]);

  const categories = tree.data?.categories ?? [];
  const labels = new Map(categories.flatMap((c) => (c.children ?? []).map((s) => [s.slug, s.label] as const)));
  const quick = QUICK.filter((s) => labels.has(s));

  useEffect(() => {
    if (!skill) return;
    let live = true;
    // Typing a place searches once it settles.
    const id = window.setTimeout(() => {
      setLoading(true);
      setError(null);
      sdk.contact
        .nearbyWorkers({ skill, locality: place.trim() || undefined, ...(coords ?? {}) })
        .then((r) => {
          if (!live) return;
          setData(r);
          setAllowance(r.allowance);
        })
        .catch((e) => {
          if (!live) return;
          setData(null);
          setError(errorText(e, t("common:state.actionFailed")));
          if ((e as { code?: string }).code === "place_needed") setEditPlace(true);
        })
        .finally(() => live && setLoading(false));
    }, place ? 400 : 0);
    return () => {
      live = false;
      window.clearTimeout(id);
    };
  }, [sdk, skill, place, coords, i18n.language, t]);

  return (
    <Screen>
      <PageHeader title={t("contact:direct.title")} purpose={t("contact:direct.purpose")} backHref="/businesses" backLabel={t("common:nav.businesses")} />
      <div className="vy-stack" style={{ gap: 16 }}>
        <div className="vy-tiles" role="group" aria-label={t("contact:direct.who")}>
          {quick.map((slug) => {
            const v = specialtyVisual(slug);
            return (
              <button key={slug} type="button" className="vy-tile" aria-pressed={skill === slug} onClick={() => setSkill(slug)}>
                <span className={`vy-trade-tile vy-trade-${v.family}`} aria-hidden="true">
                  <TradeArt name={v.art} />
                </span>
                <span className="vy-tile-label">{labels.get(slug)}</span>
              </button>
            );
          })}
        </div>
        <select className="vy-select" aria-label={t("contact:direct.other")} value={quick.includes(skill) ? "" : skill} onChange={(e) => e.target.value && setSkill(e.target.value)}>
          <option value="">{t("contact:direct.other")}</option>
          {categories.map((c) => (
            <optgroup key={c.slug} label={c.label}>
              {(c.children ?? []).map((s) => (
                <option key={s.slug} value={s.slug}>{s.label}</option>
              ))}
            </optgroup>
          ))}
        </select>

        {editPlace ? (
          <LocalityField
            id="help-place"
            label={t("contact:direct.where")}
            value={place}
            onChange={(v) => {
              setPlace(v);
              // A typed place replaces the position found earlier.
              if (v !== place) setCoords(null);
            }}
            onCoords={(lat, lng) => queueMicrotask(() => setCoords({ lat, lng }))}
          />
        ) : (
          data && (
            <p className="vy-row" style={{ gap: 8, flexWrap: "wrap" }}>
              <MapPin size={16} aria-hidden="true" />
              <span>{data.place ? t("contact:direct.near", { place: data.place }) : t("contact:direct.nearYou")}</span>
              <button type="button" className="vy-link-btn" onClick={() => setEditPlace(true)}>{t("contact:direct.change")}</button>
            </p>
          )
        )}

        {error && <p className="vy-error" role="alert">{error}</p>}
        {skill && loading && !data && <SkeletonGrid count={3} grid={false} />}
        {data && data.skill === skill && (
          <section ref={results} className="vy-stack" style={{ gap: 12, opacity: loading ? 0.6 : 1, scrollMarginTop: 88 }} aria-busy={loading}>
            <p role="status" className="vy-muted">
              {data.workers.length === 0
                ? t("contact:direct.none", { trade: data.skill_label, km: data.radius_km })
                : data.widened
                  ? t("contact:direct.widened", { count: data.workers.length, km: data.radius_km })
                  : t("contact:direct.found", { count: data.workers.length, km: data.radius_km })}
            </p>
            {data.workers.map((w) => (
              <WorkerRow key={w.listing_id} w={w} skill={data.skill} onAllowance={setAllowance} />
            ))}
            <div className="vy-row" style={{ gap: 8, flexWrap: "wrap" }}>
              <Link className="vy-btn vy-btn-secondary" href={`/businesses?skills=${data.skill}`}>{t("contact:direct.seeProfiles", { trade: data.skill_label })}</Link>
              <Link className="vy-btn vy-btn-ghost" href="/opportunities/new">{t("contact:direct.postInstead")}</Link>
            </div>
            {allowance && (
              <p className="vy-muted">
                {t("contact:direct.allowance", { used: allowance.used, limit: allowance.limit })}
                {!allowance.plan_active && <> {t("contact:direct.planHint")}</>}
              </p>
            )}
          </section>
        )}
        <p className="vy-muted">{t("contact:direct.emergency")}</p>
        <p className="vy-muted">
          {t("contact:direct.worker")} <Link className="vy-link-btn" href="/profile/contact">{t("contact:direct.workerLink")}</Link>
        </p>
      </div>
    </Screen>
  );
}

function WorkerRow({ w, skill, onAllowance }: { w: NearbyWorker; skill: string; onAllowance: (a: DirectAllowance) => void }) {
  const { t } = useTranslation(["contact", "common", "reviews"]);
  const sdk = useSdk();
  const [busy, setBusy] = useState<ContactChannel | null>(null);
  const [got, setGot] = useState<DirectContact | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [legal, setLegal] = useState<{ kind: LegalKind; channel: ContactChannel } | null>(null);

  async function contact(channel: ContactChannel) {
    setBusy(channel);
    setError(null);
    setLegal(null);
    try {
      const r = await sdk.contact.contactWorker(w.listing_id, channel, skill);
      setGot(r);
      onAllowance(r.allowance);
      // The WhatsApp page replaces this one: a new window after a request is blocked as a pop-up.
      if (channel === "whatsapp") window.location.href = r.href;
      else openContactNow(channel, r.href);
    } catch (e) {
      const kind = acceptanceKind(e);
      if (kind) setLegal({ kind, channel });
      else setError(errorText(e, t("common:state.actionFailed")));
    } finally {
      setBusy(null);
    }
  }

  const rep = w.reputation;
  const facts = [
    w.distance_label ?? w.locality,
    w.experience_years ? t("contact:direct.years", { count: w.experience_years }) : null,
    !rep || rep.new_on_vyapar || rep.interactions === 0 ? t("reviews:newOnVyapar") : t("reviews:recommendShort", { m: rep.recommends, n: rep.interactions }),
    w.rates,
  ].filter(Boolean);

  return (
    <article className="vy-card" style={{ padding: 16, display: "grid", gap: 10 }}>
      <div className="vy-stack" style={{ gap: 4 }}>
        <h3 className="vy-card-title">
          <Link href={`/listings/${w.listing_id}`}>{w.name}</Link>
          {w.verified && <BadgeCheck size={17} style={{ marginInlineStart: 6, verticalAlign: "-3px" }} role="img" aria-label={t("contact:direct.verified")} />}
        </h3>
        <p>{w.skills.join(", ")}</p>
        <p className="vy-muted">{facts.join(" · ")}</p>
      </div>
      <div className="vy-row" style={{ gap: 8, flexWrap: "wrap" }}>
        {w.channels.includes("call") && (
          <button type="button" className="vy-btn vy-btn-primary" disabled={busy !== null} onClick={() => void contact("call")}>
            <Phone size={18} aria-hidden="true" /> {busy === "call" ? t("contact:thread.opening") : t("contact:precall.call")}
          </button>
        )}
        {w.channels.includes("whatsapp") && (
          <button type="button" className="vy-btn vy-btn-secondary" disabled={busy !== null} onClick={() => void contact("whatsapp")}>
            <Icon name="whatsapp" size={18} /> {busy === "whatsapp" ? t("contact:thread.opening") : t("contact:thread.whatsapp")}
          </button>
        )}
      </div>
      {w.opens_label && <p className="vy-contact-reason">{w.opens_label}</p>}
      {/* A computer has no dialler: the number stays readable. */}
      {got && <p role="status"><a className="vy-num" href={`tel:${got.phone}`}>{got.phone}</a></p>}
      {legal && <AcceptancePrompt kind={legal.kind} onAccepted={() => void contact(legal.channel)} />}
      {error && <p className="vy-error" role="alert">{error}</p>}
    </article>
  );
}
