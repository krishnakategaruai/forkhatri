"use client";

import { useEffect, useId, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import VoiceInput from "@/components/VoiceInput";
import { getJson, query } from "@/lib/api";

/* Place of birth: one search box. Type a few letters ("vizag", "guntur",
 * "london"), pick a place; its region, country, coordinates and time zone
 * come with it from the server. No district → town → village dropdowns.
 *
 * [Owner, 2026-12-25] "All the places which people search, it should be coming
 * live." The server's own list answers while typing; a place it lacks is looked
 * up live, once the person stops typing or when they ask for all places. The
 * box also takes latitude and longitude, and a spoken name. */

export type PlaceHit = { id: string; label: string; name: string; region: string; country: string; timezone: string; district?: string; pin?: string };
export type PlaceValue = { label: string; place_id?: string };

type Props = {
  value: PlaceValue | null;
  onChange: (next: PlaceValue | null) => void;
  label: string;
  disabled?: boolean;
};

export default function PlaceSearch({ value, onChange, label, disabled }: Props) {
  const { t } = useTranslation("profile");
  const [text, setText] = useState(value?.label ?? "");
  const [hits, setHits] = useState<PlaceHit[]>([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const [searched, setSearched] = useState(false);
  const [live, setLive] = useState<"idle" | "busy" | "done" | "down">("idle");
  const listId = useId();
  const seq = useRef(0);

  // A chosen place shows its full label; typing starts a new search.
  const chosen = !!value?.place_id && text === value.label;

  useEffect(() => {
    if (chosen) return;
    const q = text.trim();
    if (q.length < 2) {
      setHits([]);
      setSearched(false);
      return;
    }
    const mine = ++seq.current;
    let later = 0;
    const timer = window.setTimeout(async () => {
      const found = (await getJson<PlaceHit[]>(`/profile/places/search${query({ q, limit: 12 })}`)) ?? [];
      if (mine !== seq.current) return;
      setHits(found);
      setLive("idle");
      setActive(0);
      setSearched(true);
      setOpen(true);
      // Nothing in the list: look it up live, once the typing has stopped.
      if (found.length === 0 && q.length >= 3) later = window.setTimeout(() => void searchLive(q, mine), 900);
    }, 180);
    return () => {
      window.clearTimeout(timer);
      window.clearTimeout(later);
    };
  }, [text, chosen]);

  async function searchLive(q: string, mine: number) {
    setLive("busy");
    const found = await getJson<PlaceHit[]>(`/profile/places/search/live${query({ q })}`);
    if (mine !== seq.current) return;
    setLive(found ? "done" : "down");
    const same = (a: PlaceHit) => `${a.name}|${a.district || a.region}|${a.country}`.toLowerCase();
    if (found) setHits((now) => [...now, ...found.filter((f) => !now.some((h) => same(h) === same(f)))]);
  }

  /* The places of the last name go at once: a quick tap must never choose one of them. */
  function type(next: string) {
    seq.current += 1;
    setHits([]);
    setSearched(false);
    setLive("idle");
    setText(next);
    setOpen(true);
    if (value?.place_id) onChange(null);
  }

  function say(said: string) {
    type(said.replace(/[.।]+$/u, ""));
  }

  function pick(hit: PlaceHit) {
    onChange({ label: hit.label, place_id: hit.id });
    setText(hit.label);
    setOpen(false);
  }

  const showList = open && !chosen && searched && text.trim().length >= 2;
  // A saved place from before the list existed: shown, but must be re-picked to be used.
  const legacy = !!value && !value.place_id && text === value.label && text !== "";

  return (
    <div className="place-search">
      <input
        className="field__input"
        type="search"
        name="birth_place_search"
        role="combobox"
        aria-label={label}
        aria-expanded={showList}
        aria-controls={listId}
        aria-autocomplete="list"
        autoComplete="off"
        placeholder={t("editor.place.placeholder")}
        value={text}
        disabled={disabled}
        onChange={(e) => type(e.target.value)}
        onKeyDown={(e) => {
          if (!showList || hits.length === 0) return;
          if (e.key === "ArrowDown") {
            e.preventDefault();
            setActive((a) => Math.min(a + 1, hits.length - 1));
          } else if (e.key === "ArrowUp") {
            e.preventDefault();
            setActive((a) => Math.max(a - 1, 0));
          } else if (e.key === "Enter") {
            e.preventDefault();
            const hit = hits[active];
            if (hit) pick(hit);
          } else if (e.key === "Escape") {
            setOpen(false);
          }
        }}
      />
      {chosen && <p className="place-search__chosen caption">✓ {t("editor.place.chosen")}</p>}
      {legacy && <p className="place-search__hint caption">{t("editor.place.repick")}</p>}
      {showList && (
        <ul className="place-search__list" id={listId} role="listbox" aria-label={label}>
          {hits.map((hit, i) => (
            <li key={hit.id} role="option" aria-selected={i === active}>
              <button
                type="button"
                className={`place-search__item${i === active ? " is-active" : ""}`}
                onMouseEnter={() => setActive(i)}
                onClick={() => pick(hit)}
              >
                <span className="place-search__name">{hit.name}</span>
                <span className="place-search__where">
                  {[
                    hit.district && hit.district !== hit.name ? hit.district : null,
                    hit.region && hit.region !== hit.name ? `${hit.region}${hit.pin ? ` ${hit.pin}` : ""}` : null,
                    hit.country,
                  ]
                    .filter(Boolean)
                    .join(", ")}
                </span>
              </button>
            </li>
          ))}
          {hits.length === 0 && (live === "done" || live === "down") && (
            <li className="place-search__empty caption" role="status">{t(live === "down" ? "editor.place.down" : "editor.place.none")}</li>
          )}
          {live === "busy" && <li className="place-search__empty caption" role="status">{t("editor.place.searching")}</li>}
          {hits.length > 0 && live !== "busy" && live !== "done" && text.trim().length >= 3 && !/\d/.test(text) && (
            <li>
              <button type="button" className="place-search__more" onClick={() => void searchLive(text.trim(), seq.current)}>
                {t(live === "down" ? "editor.place.down" : "editor.place.more")}
              </button>
            </li>
          )}
          <li className="place-search__credit" aria-hidden="true">
            {t("editor.place.credit")}
          </li>
        </ul>
      )}
      <div className="place-search__voice">
        {!disabled && <VoiceInput label={t("editor.place.speak")} onText={say} />}
      </div>
      {!chosen && <p className="caption place-search__help">{t("editor.place.help")}</p>}
    </div>
  );
}
