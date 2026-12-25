"use client";

import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import AccountButton from "@/components/AccountButton";
import ForKhatriHubLink from "@/components/ForKhatriHubLink";
import HoroscopeMatch, { type HoroscopeMatchResponse } from "@/components/HoroscopeMatch";
import PlaceSearch, { type PlaceValue } from "@/components/PlaceSearch";
import { getJson, postJson, query } from "@/lib/api";
import { BIRTH_TIME_ACCURACY, NAKSHATRAS } from "@/lib/profileCategoryConfig";
import { getCategoryAttributes, getOwnProfile } from "@/lib/profile";

import "../../me/me.css";

/* Kundli matching: any two people's birth details — a proposal that came
 * from outside Mangalya, relatives — calculated with exactly the same rules as
 * the profiles (Guna Milan as AstroSage, Porutham as ProKerala, Mangal Dosha)
 * and shown the same way. Nothing typed here is saved. Traditional matching
 * only: no predictions. A candidate's own saved details fill their side.
 *
 * [Owner, 2026-12-25] "17 gunas here, 21 with the purohit." Gunas and poruthams
 * come from the two birth stars, and a purohit starts from the star itself. So a
 * side can be given by its star and pada; a typed date and time is read back in
 * words (6 in the morning or in the evening is another star); and the result
 * opens with the stars it used and says where other panchangs count otherwise. */

/* [Owner, 2026-12-09] One field for date AND time of birth, and a name for each
 * person so the result says who was matched. Names stay in this page: they are
 * never sent to the server. */
type Person = { mine?: boolean; mode: "birth" | "star"; star: string; pada: string; name: string; date: string; time: string; accuracy: string; place: PlaceValue | null; coords: string };
const EMPTY: Person = { mode: "birth", star: "", pada: "", name: "", date: "", time: "", accuracy: "exact", place: null, coords: "" };

/* [Owner, 2026-12-09] "If people keep longitude and latitude we should get the
 * location." One box takes the pair as a map shows it ("16.3067, 80.4365");
 * the screen then says where that is, and the chart uses the coordinates. */
function parseCoords(text: string): { lat: number; lon: number } | null {
  const m = text.trim().match(/^(-?\d+(?:\.\d+)?)\s*[,;\s]\s*(-?\d+(?:\.\d+)?)$/);
  if (!m) return null;
  const lat = Number(m[1]);
  const lon = Number(m[2]);
  return Math.abs(lat) <= 90 && Math.abs(lon) <= 180 ? { lat, lon } : null;
}

function CoordsField({ who, value, onChange }: { who: string; value: string; onChange: (next: string) => void }) {
  const { t } = useTranslation(["horoscope"]);
  const [open, setOpen] = useState(value !== "");
  const [found, setFound] = useState<{ label: string; km: number } | "none" | null>(null);
  const parsed = parseCoords(value);
  const lat = parsed?.lat;
  const lon = parsed?.lon;
  useEffect(() => {
    if (lat === undefined || lon === undefined) return;
    let alive = true;
    const timer = window.setTimeout(async () => {
      const near = await getJson<{ label: string; km: number }>(`/profile/places/near${query({ lat, lon })}`);
      if (alive) setFound(near ?? "none");
    }, 300);
    return () => {
      alive = false;
      window.clearTimeout(timer);
    };
  }, [lat, lon]);
  if (!open) {
    return (
      <button type="button" className="fit__edit" onClick={() => setOpen(true)}>
        {t("horoscope:check.haveCoords")}
      </button>
    );
  }
  return (
    <>
      <label className="label" htmlFor={`${who}-coords`}>{t("horoscope:check.coords")}</label>
      <input
        id={`${who}-coords`}
        className="field__input"
        type="text"
        inputMode="decimal"
        autoComplete="off"
        placeholder="16.3067, 80.4365"
        value={value}
        onChange={(e) => {
          setFound(null);
          onChange(e.target.value);
        }}
      />
      <p className="caption">
        {value.trim() && !parsed
          ? t("horoscope:check.coordsBad")
          : found === "none"
            ? t("horoscope:check.coordsNone")
            : parsed && found
              ? t("horoscope:check.coordsNear", { place: found.label })
              : t("horoscope:check.coordsHint")}
      </p>
    </>
  );
}

/** The typed date and time in words, so a wrong AM/PM or day is seen at once. */
function inWords(date: string, time: string, lang: string): string | null {
  const d = new Date(`${date}T${time}`);
  if (Number.isNaN(d.getTime())) return null;
  const day = d.toLocaleDateString(lang, { weekday: "long", day: "numeric", month: "long", year: "numeric" });
  return `${day}, ${d.toLocaleTimeString(lang, { hour: "numeric", minute: "2-digit", hour12: true, dayPeriod: "long" })}`;
}

export default function KundliCheckPage() {
  const { t, i18n } = useTranslation(["horoscope", "profile", "common"]);
  const [groom, setGroom] = useState<Person>(EMPTY);
  const [bride, setBride] = useState<Person>(EMPTY);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<HoroscopeMatchResponse | null>(null);
  const resultRef = useRef<HTMLElement | null>(null);
  useEffect(() => {
    if (result) resultRef.current?.scrollIntoView({ block: "start" });
  }, [result]);

  // A candidate's own saved birth details fill their side.
  useEffect(() => {
    let alive = true;
    (async () => {
      const me = await getOwnProfile().catch(() => null);
      if (!me || !alive) return;
      const h = await getCategoryAttributes("horoscope").catch(() => ({}) as Awaited<ReturnType<typeof getCategoryAttributes>>);
      const val = (k: string) => (h[k]?.state === "value" ? h[k]?.value : null);
      const geo = val("birth_place_geo") as { id?: string; label?: string } | null;
      if (!alive) return;
      const mine: Person = {
        ...EMPTY,
        mine: true,
        name: (me.name ?? "").trim(),
        date: me.date_of_birth,
        time: typeof val("birth_time") === "string" ? (val("birth_time") as string) : "",
        accuracy: typeof val("birth_time_accuracy") === "string" ? (val("birth_time_accuracy") as string) : "exact",
        place: geo?.id ? { label: geo.label ?? "", place_id: String(geo.id) } : null,
        coords: "",
      };
      // Only a side nobody has touched yet: never over what was just typed.
      const fill = (p: Person) => (p === EMPTY ? mine : p);
      if (me.gender === "male") setGroom(fill);
      else setBride(fill);
    })();
    return () => {
      alive = false;
    };
  }, []);

  const ready = (p: Person) =>
    p.mode === "star" ? !!p.star && !!p.pada : !!p.date && (!!p.place?.place_id || !!parseCoords(p.coords)) && (p.accuracy === "unknown" || !!p.time);

  async function calculate() {
    setError(null);
    setResult(null);
    if (!ready(groom) || !ready(bride)) {
      setError(t("horoscope:check.incomplete"));
      return;
    }
    setBusy(true);
    const body = (p: Person) => {
      if (p.mode === "star") return { nakshatra: p.star, pada: Number(p.pada) };
      const c = parseCoords(p.coords);
      return {
        birth_date: p.date,
        birth_time: p.accuracy === "unknown" ? null : p.time,
        accuracy: p.accuracy,
        ...(c ? { latitude: c.lat, longitude: c.lon } : { place_id: p.place?.place_id }),
      };
    };
    const out = await postJson<HoroscopeMatchResponse>("/horoscope/check", { groom: body(groom), bride: body(bride) });
    setBusy(false);
    if (out.ok) setResult(out.data);
    else setError(t(out.status === 422 ? "horoscope:check.invalid" : "horoscope:unavailable"));
  }

  const side = (who: "groom" | "bride", p: Person, set: (next: Person) => void) => (
    <section className="kcheck__person" aria-labelledby={`kcheck-${who}`}>
      <h2 className="kcheck__who" id={`kcheck-${who}`}>
        {t(`horoscope:${who}`)}
        {p.mine && <span className="kcheck__mine">{t("horoscope:check.yourDetails")}</span>}
      </h2>
      <label className="label" htmlFor={`${who}-name`}>{t("horoscope:check.name")}</label>
      <input
        id={`${who}-name`}
        className="field__input"
        type="text"
        autoComplete="off"
        maxLength={60}
        value={p.name}
        onChange={(e) => set({ ...p, name: e.target.value, mine: false })}
      />
      <div className="kcheck__modes" role="group" aria-label={t("horoscope:check.modeLabel")}>
        {(["birth", "star"] as const).map((m) => (
          <button
            key={m}
            type="button"
            className={`kcheck__mode${p.mode === m ? " is-on" : ""}`}
            aria-pressed={p.mode === m}
            onClick={() => set({ ...p, mode: m })}
          >
            {t(`horoscope:check.mode.${m}`)}
          </button>
        ))}
      </div>
      {p.mode === "star" ? (
        <>
          <div className="kcheck__star">
            <div>
              <label className="label" htmlFor={`${who}-star`}>{t("profile:field.horoscope.nakshatra")}</label>
              <select id={`${who}-star`} className="field__input" value={p.star} onChange={(e) => set({ ...p, star: e.target.value })}>
                <option value="">{t("horoscope:check.choose")}</option>
                {NAKSHATRAS.map((n) => (
                  <option key={n} value={n}>{t(`profile:option.nakshatra.${n}`)}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="label" htmlFor={`${who}-pada`}>{t("horoscope:check.pada")}</label>
              <select id={`${who}-pada`} className="field__input" value={p.pada} onChange={(e) => set({ ...p, pada: e.target.value })}>
                <option value="">–</option>
                {["1", "2", "3", "4"].map((n) => (
                  <option key={n} value={n}>{n}</option>
                ))}
              </select>
            </div>
          </div>
          <p className="caption">{t("horoscope:check.starHint")}</p>
        </>
      ) : birthFields(who, p, set)}
    </section>
  );

  const birthFields = (who: "groom" | "bride", p: Person, set: (next: Person) => void) => (
    <>
      {p.accuracy === "unknown" ? (
        <>
          {/* The time is not known: only the date is asked. */}
          <label className="label" htmlFor={`${who}-date`}>{t("horoscope:check.dateOfBirth")}</label>
          <input
            id={`${who}-date`}
            className="field__input"
            type="date"
            value={p.date}
            max={new Date().toISOString().slice(0, 10)}
            onChange={(e) => set({ ...p, date: e.target.value })}
          />
        </>
      ) : (
        <>
          <label className="label" htmlFor={`${who}-datetime`}>{t("horoscope:check.dateTimeOfBirth")}</label>
          <input
            id={`${who}-datetime`}
            className="field__input"
            type="datetime-local"
            value={p.date && p.time ? `${p.date}T${p.time.slice(0, 5)}` : ""}
            max={new Date().toISOString().slice(0, 16)}
            onChange={(e) => {
              const [date = "", time = ""] = e.target.value.split("T");
              set({ ...p, date, time });
            }}
          />
          {p.date && p.time && <p className="kcheck__words">{inWords(p.date, p.time, i18n.language)}</p>}
          {/^0[0-5]:/.test(p.time) && <p className="caption">{t("horoscope:check.afterMidnight")}</p>}
        </>
      )}
      <label className="label" htmlFor={`${who}-accuracy`}>{t("profile:field.horoscope.birth_time_accuracy")}</label>
      <select id={`${who}-accuracy`} className="field__input" value={p.accuracy} onChange={(e) => set({ ...p, accuracy: e.target.value })}>
        {BIRTH_TIME_ACCURACY.map((a) => (
          <option key={a} value={a}>
            {t(`profile:option.birth_time_accuracy.${a}`)}
          </option>
        ))}
      </select>
      <span className="label">{t("profile:field.horoscope.birth_place")}</span>
      <PlaceSearch label={t("profile:field.horoscope.birth_place")} value={p.place} onChange={(next) => set({ ...p, place: next })} />
      <CoordsField who={who} value={p.coords} onChange={(coords) => set({ ...p, coords })} />
    </>
  );

  const who = (p: Person, fallback: "groom" | "bride") => p.name.trim() || t(`horoscope:${fallback}`);

  return (
    <>
      <header className="topbar">
        <h1 className="topbar__title">{t("horoscope:check.title")}</h1>
        <div className="topbar__actions">
          <ForKhatriHubLink />
          <AccountButton />
        </div>
      </header>
      <main className="screen kcheck">
        {result ? (
          <section className="kcheck__result" ref={resultRef}>
            <div className="kcheck__resulthead">
              <h2 className="kcheck__names">
                {who(groom, "groom")} &amp; {who(bride, "bride")}
              </h2>
              <button type="button" className="btn btn--ghost" onClick={() => setResult(null)}>
                {t("horoscope:check.change")}
              </button>
            </div>
            <HoroscopeMatch result={result} names={{ groom: groom.name.trim(), bride: bride.name.trim() }} />
            <section className="kcheck__why" aria-labelledby="kcheck-why">
              <h2 id="kcheck-why" className="hmatch__subtitle">{t("horoscope:why.title")}</h2>
              <ul>
                {(["star", "time", "rules"] as const).map((k) => (
                  <li key={k}>{t(`horoscope:why.${k}`)}</li>
                ))}
              </ul>
            </section>
          </section>
        ) : (
          <>
        <p className="caption kcheck__intro">{t("horoscope:check.intro")}</p>
        <div className="kcheck__people">
          {side("groom", groom, setGroom)}
          {side("bride", bride, setBride)}
        </div>
        {error && <p className="kcheck__error" role="alert">{error}</p>}
        <button type="button" className="cta kcheck__go" disabled={busy} onClick={() => void calculate()}>
          {busy ? t("horoscope:check.calculating") : t("horoscope:check.calculate")}
        </button>
        <p className="caption">{t("horoscope:check.notSaved")}</p>
          </>
        )}
      </main>
    </>
  );
}
