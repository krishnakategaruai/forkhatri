"use client";

import { useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { ApiError } from "@/lib/sdk";
import { useSdk } from "@/lib/sdk/react";
import { dateLocale } from "@/lib/i18n/languages";
import LanguageSwitcher from "@/app/components/LanguageSwitcher";
import { clockIn, offsetMinutes } from "./time";
import { useNow } from "./useNow";
import { Mark } from "./Nav";

const CITIES: [string, string][] = [
  ["San Francisco", "America/Los_Angeles"], ["São Paulo", "America/Sao_Paulo"], ["Lagos", "Africa/Lagos"],
  ["Berlin", "Europe/Berlin"], ["Dubai", "Asia/Dubai"], ["Bengaluru", "Asia/Kolkata"], ["Manila", "Asia/Manila"], ["Sydney", "Australia/Sydney"],
];

/** Real clocks: who in the world is at work right now. */
function WorldClocks() {
  const now = useNow();
  const { t, i18n } = useTranslation("lc");
  return (
    <ul className="lc-clocks">
      {CITIES.map(([city, zone]) => {
        const hour = now ? (((now.getUTCHours() * 60 + now.getUTCMinutes() + (offsetMinutes(zone, now) ?? 0)) / 60) % 24 + 24) % 24 : 0;
        const working = !!now && hour >= 9 && hour < 18;
        return (
          <li key={zone} data-on={working || undefined}>
            <span>{city}</span>
            <time>{now ? clockIn(zone, now, dateLocale(i18n.language)) : "\u00a0"}</time>
            <em>{now ? (working ? t("auth.atWork") : t("auth.offWork")) : ""}</em>
          </li>
        );
      })}
    </ul>
  );
}

export default function AuthScreen({ onDone }: { onDone: () => Promise<void> }) {
  const sdk = useSdk();
  const { t, i18n } = useTranslation(["lc", "common"]);
  const [mode, setMode] = useState<"in" | "up">("in");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [show, setShow] = useState(false);
  const [country, setCountry] = useState("");
  const [countries, setCountries] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    sdk.account.regions().then((r) => {
      const codes = Object.keys(r.countries);
      setCountries(codes);
      const guess = navigator.language.split("-")[1]?.toUpperCase();
      if (guess && codes.includes(guess)) setCountry((c) => c || guess);
    }).catch(() => setCountries([]));
  }, [sdk]);

  const countryNames = useMemo(() => {
    const names = new Intl.DisplayNames([i18n.language], { type: "region" });
    return countries.map((c) => [c, names.of(c) ?? c] as const).sort((a, b) => a[1].localeCompare(b[1], i18n.language));
  }, [countries, i18n.language]);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      if (mode === "in") await sdk.account.signIn({ email, password });
      else await sdk.account.signUp({ name, email, password, country: country || null, timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || null });
      await onDone();
    } catch (err) {
      setError(err instanceof ApiError && typeof err.detail === "string" ? err.detail : t("lc:auth.offline"));
      setBusy(false);
    }
  }

  return (
    <main className="lc-auth">
      <section className="lc-auth-side">
        <div className="lc-brand"><Mark /> LetsConnect</div>
        <div>
          <h1>{t("lc:auth.headline")}</h1>
          <p>{t("lc:auth.sub")}</p>
        </div>
        <WorldClocks />
      </section>
      <section className="lc-auth-form">
        <div className="lc-auth-lang"><LanguageSwitcher /></div>
        <form onSubmit={submit}>
          <h2>{t(mode === "in" ? "lc:auth.signInTitle" : "lc:auth.signUpTitle")}</h2>
          {mode === "up" && (
            <label>{t("lc:auth.name")}
              <input className="vy-input" required minLength={2} maxLength={80} autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} />
            </label>
          )}
          <label>{t("lc:auth.email")}
            <input className="vy-input" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />
          </label>
          <label>{t("lc:auth.password")}
            <span className="lc-password">
              <input className="vy-input" type={show ? "text" : "password"} aria-label={t("lc:auth.password")} required minLength={mode === "up" ? 8 : 1} autoComplete={mode === "in" ? "current-password" : "new-password"} value={password} onChange={(e) => setPassword(e.target.value)} />
              <button type="button" onClick={() => setShow((s) => !s)}>{t(show ? "lc:auth.hide" : "lc:auth.show")}</button>
            </span>
            {mode === "up" && <small>{t("lc:auth.passwordHint")}</small>}
          </label>
          {mode === "up" && (
            <label>{t("lc:auth.country")}
              <select className="vy-input" required value={country} onChange={(e) => setCountry(e.target.value)}>
                <option value="" disabled>{t("lc:auth.countryPick")}</option>
                {countryNames.map(([code, label]) => <option key={code} value={code}>{label}</option>)}
              </select>
              <small>{t("lc:auth.countryHint")}</small>
            </label>
          )}
          {error && <p className="vy-error" role="alert">{error}</p>}
          <button className="vy-btn vy-btn-primary" disabled={busy}>{busy ? t("lc:auth.wait") : t(mode === "in" ? "lc:auth.signIn" : "lc:auth.signUp")}</button>
          <p className="lc-auth-switch">
            {t(mode === "in" ? "lc:auth.newHere" : "lc:auth.haveAccount")}{" "}
            <button type="button" onClick={() => { setMode(mode === "in" ? "up" : "in"); setError(null); }}>{t(mode === "in" ? "lc:auth.signUp" : "lc:auth.signIn")}</button>
          </p>
        </form>
      </section>
    </main>
  );
}
