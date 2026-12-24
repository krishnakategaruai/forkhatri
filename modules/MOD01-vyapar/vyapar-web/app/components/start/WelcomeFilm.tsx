"use client";
// The start film (owner, 24 Dec 2026: "a person walking on street of shops to
// find job"). Someone with a bag walks down a lit bazaar lane past a contractor,
// a tailor, a design studio and a person who is hiring; the Vyapar sign comes on,
// a shopkeeper waves, they step into the light, and the light opens on the app.
//
// lib/welcome.ts runs it (before React loads): when it plays, on which screens,
// skipping, and what happens on a slow or saving phone. This holds the picture
// and the words. Hidden from screen readers and never focusable; the app is under it.
// How the film was made: docs/start-film/README.md.
import { useLayoutEffect, useRef, type CSSProperties } from "react";
import { useTranslation } from "react-i18next";
import { BASE_PATH } from "@/lib/base-path";

/** Named here, not in the stylesheet, so they follow the address Vyapar is served at. */
const PICTURES = Object.fromEntries(
  ["phone", "wide", "phone-still", "wide-still"].map((n) => [`--wl-${n}`, `url("${BASE_PATH}/start/${n}.webp")`]),
) as CSSProperties;
const EMPTY = { __html: "" };

export default function WelcomeFilm() {
  const { t } = useTranslation("common");
  const stage = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    // If React had to draw this again, the running film moves into the new picture.
    const film = (window as unknown as { __vyFilm?: HTMLVideoElement }).__vyFilm;
    if (film && stage.current && film.parentNode !== stage.current) {
      stage.current.appendChild(film);
      film.play().catch(() => {});
    }
  }, []);
  return (
    <div id="vy-welcome" className="vy-wl" style={PICTURES} aria-hidden="true">
      <div ref={stage} id="vy-film" className="wl-film" dangerouslySetInnerHTML={EMPTY} suppressHydrationWarning />
      <span className="wl-host">ForKhatri</span>
      <div className="wl-words">
        <span className="wl-w1">{t("welcome.jobs")}</span>
        <span className="wl-w2">{t("welcome.freelance")}</span>
        <span className="wl-w3">{t("welcome.contracts")}</span>
        <span className="wl-w4">{t("welcome.here")}</span>
      </div>
      <span className="wl-skip">{t("welcome.skip")}</span>
      <span className="wl-light" />
    </div>
  );
}
