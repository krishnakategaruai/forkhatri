"use client";

import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { span } from "@/lib/format";

/* Movement that CSS cannot do alone. Everything here is decoration: with reduced motion on, it does nothing
   and the finished state shows at once. */

export const still = () => typeof window === "undefined" || window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** A figure that counts up to its value when it appears, and from the old value when it changes. */
export function Count({ value, format = String }: { value: number; format?: (n: number) => string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const from = useRef(0);
  const fmt = useRef(format);
  useEffect(() => { fmt.current = format; });
  useEffect(() => {
    const el = ref.current, start = from.current;
    from.current = value;
    if (!el || start === value || document.hidden || still()) return;
    const t0 = performance.now(), ms = 900;
    let raf = 0;
    const step = (now: number) => {
      const p = Math.min(1, Math.max(0, now - t0) / ms);
      el.textContent = fmt.current(p === 1 ? value : Math.round(start + (value - start) * (1 - (1 - p) ** 4)));
      if (p < 1) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => { cancelAnimationFrame(raf); el.textContent = fmt.current(value); };
  }, [value]);
  return <span ref={ref} className="num">{format(value)}</span>;
}

/** The highlight behind the chosen tab. It lives inside the row of tabs and slides to whichever one is current. */
export function Glide({ at = '[aria-current="page"],[aria-selected="true"]' }: { at?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    const el = ref.current, box = el?.parentElement;
    if (!el || !box) return;
    const place = () => {
      const on = box.querySelector<HTMLElement>(at);
      const r = on?.getBoundingClientRect(), b = box.getBoundingClientRect();
      if (!r || !r.width) { el.style.opacity = "0"; return; }
      // The first placing is not a movement.
      const first = el.style.opacity !== "1";
      if (first) el.style.transition = "none";
      Object.assign(el.style, { opacity: "1", width: `${r.width}px`, height: `${r.height}px`, transform: `translate(${r.left - b.left - box.clientLeft + box.scrollLeft}px, ${r.top - b.top - box.clientTop}px)` });
      if (first) { void el.offsetWidth; el.style.transition = ""; }
    };
    const size = new ResizeObserver(place);
    size.observe(box);
    for (const c of box.children) if (c !== el) size.observe(c);
    const change = new MutationObserver(place);
    change.observe(box, { subtree: true, childList: true, attributes: true, attributeFilter: ["aria-current", "aria-selected"] });
    return () => { size.disconnect(); change.disconnect(); };
  }, [at]);
  return <span ref={ref} className="glide" style={{ opacity: 0 }} aria-hidden />;
}

/** A ring that fills to a percentage. */
export function Ring({ percent, size = 92, label }: { percent: number; size?: number; label: string }) {
  return (
    <span className="ringed" style={{ width: size, height: size }} role="progressbar" aria-valuenow={percent} aria-valuemin={0} aria-valuemax={100} aria-label={label}>
      <svg viewBox="0 0 100 100" aria-hidden><circle cx="50" cy="50" r="42" pathLength="100" /><circle className="fill" cx="50" cy="50" r="42" pathLength="100" style={{ strokeDashoffset: 100 - percent }} /></svg>
      <span className="strong"><Count value={percent} format={(n) => `${n}%`} /></span>
    </span>
  );
}

const UNITS = [["day", 86400], ["hour", 3600], ["minute", 60], ["second", 1]] as const;

/** Time left, ticking every second. Read aloud as a sentence; `quiet` when the page already says it. */
export function Countdown({ to, quiet = false }: { to: string; quiet?: boolean }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => { const h = window.setInterval(() => setNow(Date.now()), 1000); return () => window.clearInterval(h); }, []);
  const ms = new Date(to).getTime() - now;
  if (ms <= 0) return null;
  const secs = Math.floor(ms / 1000);
  const parts = UNITS.map(([unit, size], i) => ({ unit, n: Math.floor((i ? secs % UNITS[i - 1][1] : secs) / size) }));
  const shown = parts[0].n > 0 ? parts.slice(0, 3) : parts.slice(1);
  return (
    <span className="countdown">
      {!quiet && <span className="sr">{t("bookings.card.starts_in", { time: span(ms, lang) })}</span>}
      {shown.map(({ unit, n }) => {
        const name = new Intl.NumberFormat(`${lang}-IN`, { style: "unit", unit, unitDisplay: "short" }).formatToParts(n).find((p) => p.type === "unit")?.value;
        return <span key={unit} className="cd" aria-hidden><b className="num" key={n}>{String(n).padStart(2, "0")}</b><small>{name}</small></span>;
      })}
    </span>
  );
}

const PIECES = ["#f5a524", "#e2573c", "#4fc3a9", "#7aa9f0", "#c43a72"];

/** Throws a handful of confetti out of whatever was just pressed (or the middle of the screen). */
export function burst(from?: Element | null, n = 14) {
  if (still()) return;
  const r = from?.getBoundingClientRect();
  const x = r?.width ? r.left + r.width / 2 : window.innerWidth / 2, y = r?.width ? r.top + r.height / 2 : window.innerHeight / 3;
  const layer = document.createElement("div");
  layer.className = "burst";
  layer.setAttribute("aria-hidden", "true");
  document.body.append(layer);
  // A popover is drawn above an open dialog, and stays when that dialog closes.
  if (layer.showPopover) { layer.popover = "manual"; layer.showPopover(); }
  const far = n > 20 ? 190 : 62;
  const runs = Array.from({ length: n }, (_, i) => {
    const p = document.createElement("i");
    const a = (i / n) * Math.PI * 2 + Math.random() * 0.5, d = far * (0.55 + Math.random() * 0.6);
    p.style.cssText = `left:${x}px;top:${y}px;background:${PIECES[i % PIECES.length]};border-radius:${i % 3 ? 2 : 9}px`;
    layer.append(p);
    return p.animate([
      { transform: "translate(-50%,-50%) scale(.3)", opacity: 1 },
      { transform: `translate(${Math.cos(a) * d}px, ${Math.sin(a) * d}px) rotate(${i * 50}deg) scale(1)`, opacity: 1, offset: 0.55, easing: "ease-in" },
      { transform: `translate(${Math.cos(a) * d * 1.15}px, ${Math.sin(a) * d + far * 0.7}px) rotate(${i * 110}deg) scale(.7)`, opacity: 0 },
    ], { duration: n > 20 ? 1300 : 700, easing: "cubic-bezier(.1,.8,.3,1)", fill: "both" }).finished;
  });
  void Promise.allSettled(runs).then(() => layer.remove());
}

const TILT = ".pcard, .area, .face, .svc";

/** Cards lean towards the pointer, the hero has depth, and buttons ripple where they are pressed. */
export function PointerFx() {
  useEffect(() => {
    if (still()) return;
    const fine = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
    let raf = 0;
    const move = (e: PointerEvent) => {
      if (raf || !(e.target instanceof Element)) return;
      const target = e.target;
      raf = requestAnimationFrame(() => {
        raf = 0;
        const card = target.closest<HTMLElement>(TILT) ?? target.closest<HTMLElement>(".hero");
        if (!card) return;
        const r = card.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
        for (const [k, v] of Object.entries({ "--mx": `${x * 100}%`, "--my": `${y * 100}%`, "--rx": `${(0.5 - y) * 7}deg`, "--ry": `${(x - 0.5) * 7}deg`, "--px": `${(x - 0.5).toFixed(3)}`, "--py": `${(y - 0.5).toFixed(3)}` })) card.style.setProperty(k, v);
      });
    };
    const down = (e: PointerEvent) => {
      const el = e.target instanceof Element ? e.target.closest<HTMLElement>(".btn, .chip, .area") : null;
      if (!el || el.matches(":disabled")) return;
      const r = el.getBoundingClientRect(), dot = document.createElement("span");
      dot.className = "ripple";
      dot.setAttribute("aria-hidden", "true");
      dot.style.cssText = `left:${e.clientX - r.left}px;top:${e.clientY - r.top}px;width:${r.width * 2.2}px`;
      dot.addEventListener("animationend", () => dot.remove());
      el.append(dot);
    };
    if (fine) document.addEventListener("pointermove", move, { passive: true });
    document.addEventListener("pointerdown", down, { passive: true });
    return () => { cancelAnimationFrame(raf); document.removeEventListener("pointermove", move); document.removeEventListener("pointerdown", down); };
  }, []);
  return null;
}

/** Runs a change of appearance as a circle that opens from the point that was pressed. */
export function reveal(e: React.MouseEvent, change: () => void) {
  if (still() || !document.startViewTransition) { change(); return; }
  const x = e.clientX || window.innerWidth / 2, y = e.clientY || window.innerHeight / 2;
  const far = Math.hypot(Math.max(x, window.innerWidth - x), Math.max(y, window.innerHeight - y));
  const root = document.documentElement;
  root.dataset.reveal = "";
  const vt = document.startViewTransition(change);
  void vt.ready.then(() => root.animate({ clipPath: [`circle(0 at ${x}px ${y}px)`, `circle(${far}px at ${x}px ${y}px)`] }, { duration: 620, easing: "cubic-bezier(.4,0,.2,1)", pseudoElement: "::view-transition-new(root)" })).catch(() => {});
  void vt.finished.finally(() => { delete root.dataset.reveal; });
}

/** Small moving pictures for empty screens. */
export function Scene({ kind = "talk" }: { kind?: "talk" | "search" | "calendar" }) {
  return (
    <svg className={`scene scene-${kind}`} viewBox="0 0 220 130" aria-hidden>
      <ellipse className="sc-floor" cx="110" cy="122" rx="84" ry="5" />
      {kind === "calendar" ? (
        <>
          <g className="sc-page"><rect x="66" y="24" width="88" height="90" rx="14" className="sc-paper" /><path d="M66 38a14 14 0 0 1 14-14h60a14 14 0 0 1 14 14v10H66z" fill="#e2573c" /><rect x="84" y="16" width="7" height="17" rx="3.5" fill="#0f6b5c" /><rect x="129" y="16" width="7" height="17" rx="3.5" fill="#0f6b5c" />
            {[0, 1, 2, 3, 4, 5, 6, 7].map((i) => <rect key={i} className="sc-day" x={78 + (i % 4) * 17} y={60 + Math.floor(i / 4) * 20} width="12" height="12" rx="4" style={{ animationDelay: `${i * 0.3}s` }} />)}</g>
          <circle className="sc-a" cx="40" cy="52" r="11" fill="#f5a524" /><circle className="sc-b" cx="182" cy="82" r="8" fill="#2f6fd0" />
        </>
      ) : (
        <>
          {kind === "search" && <g className="sc-dim">{[["#0f8a74", 40], ["#c43a72", 110], ["#2f6fd0", 180]].map(([c, x]) => <g key={x} fill={String(c)}><circle cx={x} cy="58" r="15" /><path d={`M${Number(x) - 25} 106a25 25 0 0 1 50 0z`} /></g>)}</g>}
          {kind === "search" ? (
            <g className="sc-lens"><circle cx="110" cy="66" r="29" fill="rgba(255,255,255,.35)" stroke="#f5a524" strokeWidth="8" /><path d="m131 88 17 18" stroke="#f5a524" strokeWidth="11" strokeLinecap="round" /></g>
          ) : (
            <>
              <g className="sc-a" fill="#0f8a74"><circle cx="62" cy="72" r="17" /><path d="M34 120a28 28 0 0 1 56 0z" /></g>
              <g className="sc-b" fill="#e2573c"><circle cx="158" cy="72" r="17" /><path d="M130 120a28 28 0 0 1 56 0z" /></g>
              <g className="sc-say one"><path d="M66 12h46a11 11 0 0 1 11 11v10a11 11 0 0 1-11 11H80l-12 10 2-10h-4a11 11 0 0 1-11-11V23a11 11 0 0 1 11-11z" fill="#f5a524" />{[74, 89, 104].map((x, i) => <circle key={x} className="sc-dot" cx={x} cy="28" r="4" fill="#fff" style={{ animationDelay: `${i * 0.18}s` }} />)}</g>
              <g className="sc-say two"><path d="M146 26h26a10 10 0 0 1 10 10v8a10 10 0 0 1-10 10h-6l2 8-10-8h-12a10 10 0 0 1-10-10v-8a10 10 0 0 1 10-10z" className="sc-paper" /><path d="M147 37h24M147 45h15" stroke="#2f6fd0" strokeWidth="4" strokeLinecap="round" /></g>
            </>
          )}
        </>
      )}
    </svg>
  );
}
