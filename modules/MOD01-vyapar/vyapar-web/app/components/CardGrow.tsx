"use client";

// ======================================================================
// [Motion 2026-12 — "card grows into the page"] A feed card and the detail
// screen it opens are the same object. The tapped card carries a view
// transition name that the detail screen's <Screen grow=…> also carries,
// so the browser grows the card into the page (and shrinks the page back
// into the card on Back) instead of cutting between two unrelated screens.
//
// Only ONE card may carry the name: two elements with the same name make
// the browser skip the whole transition. The same post can sit in two feed
// rows, so each card states its `slot` (which row it is in) and the store
// remembers the slot that was tapped, not just the post id.
// Without View Transitions support nothing animates and nothing breaks.
// ======================================================================

import * as React from "react";

type VTProps = { name?: string; share?: string; default?: string; children: React.ReactNode };
const ViewTransition =
  (React as unknown as { ViewTransition?: React.ComponentType<VTProps> }).ViewTransition ??
  (({ children }: VTProps) => <>{children}</>);

// Module scope on purpose: it must survive the list unmounting while the
// detail screen is open, so the right card can take the name back.
let opened: { key: string; slot: string } | null = null;

/** The view-transition name both ends share. */
export function growName(kind: "opp" | "biz", id: string): string {
  return `vy-grow-${kind}-${id}`;
}

/** For the card: whether it holds the name, and the click handler that claims it. */
export function useCardGrow(name: string, slot: string) {
  const [named, setNamed] = React.useState(() => opened?.key === name && opened.slot === slot);
  const claim = React.useCallback(() => {
    opened = { key: name, slot };
    setNamed(true);
  }, [name, slot]);
  return { name: named ? name : undefined, claim };
}

export function CardGrow({ name, children }: { name: string | undefined; children: React.ReactNode }) {
  return (
    <ViewTransition name={name} share="vy-grow" default="none">
      {children}
    </ViewTransition>
  );
}

/** The card's markers, so the Back shrink can find the right one in the list. */
export function growCardAttrs(name: string | undefined, slot: string) {
  return name ? { "data-grow-card": name, "data-grow-slot": slot } : {};
}

type GrowPop = PopStateEvent & { vyGrow?: true; hasUAVisualTransition?: boolean };

// Timers, not animation frames: while a view transition waits for its
// update, the browser renders nothing, so frame callbacks never come.
function waitFor<T>(find: () => T | null, ms: number): Promise<T | null> {
  return new Promise((resolve) => {
    const end = performance.now() + ms;
    const tick = () => {
      const hit = find();
      if (hit || performance.now() > end) resolve(hit);
      else setTimeout(tick, 16);
    };
    tick();
  });
}

function mark(el: HTMLElement | null, name: string, cls = "vy-grow") {
  if (!el) return;
  el.style.setProperty("view-transition-name", name);
  el.style.setProperty("view-transition-class", cls);
}
function unmark(el: HTMLElement | null) {
  el?.style.removeProperty("view-transition-name");
  el?.style.removeProperty("view-transition-class");
}

/**
 * Back (the phone's back gesture or the browser button) is a popstate, and
 * React applies popstate updates synchronously, so no view transition runs
 * and the page would just cut back to the list. While a detail screen with
 * a grow name is open, the listener below catches that popstate first,
 * starts the view transition itself, replays the same popstate inside it
 * for the router, and names the card the person came from so the page
 * shrinks back into it. Anything unusual (no support, reduced motion, the
 * browser's own back animation, the card not on screen) leaves Back
 * exactly as it was.
 *
 * The listener is added once, when this module loads: that is before the
 * router adds its own popstate listener, so it runs first. Added later (in
 * an effect) it would run after the router had already swapped the page.
 */
let growPage: { name: string; root: React.RefObject<HTMLElement | null> } | null = null;

function onGrowPop(e: Event) {
  const ev = e as GrowPop;
  if (ev.vyGrow || ev.hasUAVisualTransition || typeof document.startViewTransition !== "function") return;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  if (!growPage || !growPage.root.current || !opened || opened.key !== growPage.name) {
    backSlide(e, ev);
    return;
  }
  const { name, root } = growPage;
  const page = root.current;
  if (!page) return;
  const slot = opened.slot;
  e.stopImmediatePropagation();
  mark(page, name);
  let card: HTMLElement | null = null;
  const vt = document.startViewTransition(async () => {
    unmark(page);
    const replay = new PopStateEvent("popstate", { state: ev.state }) as GrowPop;
    replay.vyGrow = true;
    window.dispatchEvent(replay);
    card = await waitFor(
      () => document.querySelector<HTMLElement>(`[data-grow-card="${CSS.escape(name)}"][data-grow-slot="${CSS.escape(slot)}"]`),
      350,
    );
    mark(card, name);
  });
  vt.finished.finally(() => unmark(card)).catch(() => undefined);
}

// [Motion 2026-12-21, KKAI motion §1 "continuity"] Back that is not a card
// shrink still says "you went back": the page slides out to the right and the
// previous one comes in from the left, the same slide an in-app back link
// gives (vy-nav-back in globals.css). The top bar and the phone bar carry
// their own view-transition names, so they stay still. Popstate updates are
// synchronous, so React cannot run this itself: the same catch-and-replay as
// the card shrink above. No screen mounted, the browser's own back animation,
// or reduced motion: Back stays exactly as it was.
let screenPage: React.RefObject<HTMLElement | null> | null = null;
const PAGE_NAME = "vy-page";

function backSlide(e: Event, ev: GrowPop) {
  const page = screenPage?.current;
  if (!page) return;
  e.stopImmediatePropagation();
  mark(page, PAGE_NAME, "vy-nav-back");
  let next: HTMLElement | null = null;
  const vt = document.startViewTransition(async () => {
    unmark(page);
    const replay = new PopStateEvent("popstate", { state: ev.state }) as GrowPop;
    replay.vyGrow = true;
    window.dispatchEvent(replay);
    next = await waitFor(() => {
      const m = document.querySelector<HTMLElement>("main.vy-shell");
      return m && m !== page ? m : null;
    }, 350);
    mark(next, PAGE_NAME, "vy-nav-back");
  });
  vt.finished.finally(() => unmark(next)).catch(() => undefined);
}

/** Every <Screen> registers its <main>, so a plain Back can slide it out. */
export function useBackSlide(root: React.RefObject<HTMLElement | null>) {
  React.useEffect(() => {
    screenPage = root;
    return () => {
      if (screenPage === root) screenPage = null;
    };
  }, [root]);
}

if (typeof window !== "undefined") window.addEventListener("popstate", onGrowPop, { capture: true });

export function useGrowBack(name: string | undefined, root: React.RefObject<HTMLElement | null>) {
  React.useEffect(() => {
    if (!name) return;
    const mine = { name, root };
    growPage = mine;
    return () => {
      if (growPage === mine) growPage = null;
    };
  }, [name, root]);
}
