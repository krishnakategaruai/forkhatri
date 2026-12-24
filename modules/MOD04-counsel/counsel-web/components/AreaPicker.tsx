"use client";

/* What a consultant knows: the page shows only the chosen areas, each with its years
   beside it. The full list opens on request and is searched in the person's own words. */

import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Check, Minus, Plus, Search, ShieldAlert, Star, X } from "lucide-react";
import type { Expertise } from "@/lib/api";
import { AreaIcon } from "@/components/AreaIcon";
import { Dialog } from "@/components/ui";

export type Chosen = { id: string; years: number; primary: boolean };
// The server checks the same limits. 0 years means "not filled in yet".
export const MIN_YEARS = 1, MAX_YEARS = 60, MAX_AREAS = 8;

/** Every typed word must start a word of the area's name or of what people call it. */
export function areaMatches(a: Expertise, query: string): boolean {
  const cut = (s: string) => s.toLowerCase().split(/[\s,&/.-]+/).filter(Boolean);
  const words = [...cut(a.name), ...(a.words ?? []).flatMap(cut)];
  return cut(query).every((q) => words.some((w) => w.startsWith(q)));
}

export function AreaPicker({ areas, value, onChange, tried, onRequest }: {
  areas: Expertise[]; value: Chosen[]; onChange: (next: Chosen[]) => void; tried: boolean; onRequest: (name: string) => void;
}) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const list = useRef<HTMLUListElement>(null);
  const full = value.length >= MAX_AREAS;
  const wrong = (y: number) => y > MAX_YEARS || (y < MIN_YEARS && tried);
  const nameOf = (id: string) => areas.find((a) => a.id === id)?.name ?? id;
  const found = areas.filter((a) => areaMatches(a, q));

  const setYears = (id: string, years: number) => onChange(value.map((x) => (x.id === id ? { ...x, years } : x)));
  const remove = (id: string) => {
    const next = value.filter((x) => x.id !== id);
    onChange(next.some((x) => x.primary) ? next : next.map((x, i) => ({ ...x, primary: i === 0 })));
  };
  const toggle = (id: string) => {
    if (value.some((x) => x.id === id)) remove(id);
    else if (!full) onChange([...value, { id, years: 0, primary: value.length === 0 }]);
  };
  const close = () => {
    setOpen(false); setQ("");
    // Straight on to the one thing still missing: the years of a new area.
    if (value.some((x) => !x.years)) requestAnimationFrame(() => Array.from(list.current?.querySelectorAll("input") ?? []).find((i) => !i.value)?.focus());
  };

  return (
    <div className="stack">
      {value.length > 0 && (
        <ul className="my-areas" ref={list}>
          {value.map((e) => (
            <li key={e.id} className="area-row">
              <span className="tile-icon sm" aria-hidden><AreaIcon id={e.id} size={18} /></span>
              <span className="area-name">{nameOf(e.id)}</span>
              <div className="area-set">
                <div className="stepper" role="group" aria-label={`${nameOf(e.id)}, ${t("profile.years")}`} data-bad={wrong(e.years)}>
                  <button type="button" aria-label={t("profile.years_less")} disabled={e.years <= MIN_YEARS} onClick={() => setYears(e.id, Math.min(e.years - 1, MAX_YEARS))}><Minus size={15} aria-hidden /></button>
                  <label><input inputMode="numeric" maxLength={3} placeholder="?" aria-label={`${nameOf(e.id)}, ${t("profile.years")}`} aria-invalid={wrong(e.years)} aria-describedby={wrong(e.years) ? "years-problem" : undefined}
                    value={e.years || ""} onChange={(ev) => setYears(e.id, Number(ev.target.value.replace(/\D/g, "")) || 0)} /><span aria-hidden>{t("profile.years")}</span></label>
                  <button type="button" aria-label={t("profile.years_more")} disabled={e.years >= MAX_YEARS} onClick={() => setYears(e.id, e.years + 1)}><Plus size={15} aria-hidden /></button>
                </div>
                {value.length > 1 && <button type="button" className="main-pick" aria-pressed={e.primary} onClick={() => onChange(value.map((x) => ({ ...x, primary: x.id === e.id })))}><Star size={15} fill={e.primary ? "currentColor" : "none"} aria-hidden />{t(e.primary ? "profile.primary" : "profile.make_main")}</button>}
              </div>
              <button type="button" className="icon-btn area-x" aria-label={`${t("common.remove")}: ${nameOf(e.id)}`} onClick={() => remove(e.id)}><X size={16} aria-hidden /></button>
            </li>
          ))}
        </ul>
      )}
      {value.some((e) => wrong(e.years)) && <p id="years-problem" className="field-problem" role="alert">{t("save.need_years")}</p>}
      <button type="button" className="area-add" data-bad={tried && !value.length} onClick={() => setOpen(true)}>
        <span className="tile-icon sm" aria-hidden><Plus size={18} /></span>
        <span className="grow"><b>{t(value.length ? "profile.area_add_more" : "profile.area_add")}</b><span className="tiny muted">{t("profile.area_count", { n: value.length, max: MAX_AREAS })}</span></span>
      </button>

      <Dialog open={open} onClose={close} title={t("profile.what")}>
        <label className="area-search"><Search size={17} aria-hidden /><input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("profile.area_search")} aria-label={t("profile.area_search")} /></label>
        <ul className="area-list" key={open ? "open" : "shut"}>
          {found.map((a) => {
            const on = value.some((x) => x.id === a.id);
            return (
              <li key={a.id}>
                <button type="button" aria-pressed={on} disabled={full && !on} onClick={() => toggle(a.id)}>
                  <span className="tile-icon sm" aria-hidden><AreaIcon id={a.id} size={18} /></span>
                  <span className="grow">{a.name}{a.regulated && <span className="needs"><ShieldAlert size={13} aria-hidden />{t("profile.needs_proof")}</span>}</span>
                  <span className="area-check" aria-hidden><Check size={14} strokeWidth={3} /></span>
                </button>
              </li>
            );
          })}
          {!found.length && <li className="small muted area-none">{t("profile.area_none", { q: q.trim() })}</li>}
        </ul>
        <div className="between area-foot">
          <button type="button" className="link small" onClick={() => { const name = q.trim(); setOpen(false); setQ(""); onRequest(name); }}>{t("profile.request_area")}</button>
          <button type="button" className="btn btn-primary" onClick={close}>{t("profile.area_done", { n: value.length, max: MAX_AREAS })}</button>
        </div>
      </Dialog>
    </div>
  );
}
