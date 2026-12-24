"use client";

// [Design language 2026-09-29, §11] Primary navigation, one source of truth
// for two presentations (CSS-swapped at 900px, no hydration mismatch):
//
//  Desktop (≥900): a quiet 232px side rail under the top bar (Linear's
//  "reduce visual noise… increase hierarchy and density"): Post first, as
//  an ink button (the screen's own primary action keeps the one brand
//  fill), then Discover, Businesses, Activity, Profile as 44px rows with
//  icon + word; the current page gets the neutral selected fill and a
//  brand icon.
//
//  Phone: the floating command hub, now always open — a pill in the thumb
//  zone with every destination as icon + word (low-literacy research:
//  icons alone are opaque, hidden menus are missed; the old collapsed ✦
//  orb hid all five). Post is the raised ink circle in the middle. While
//  scrolling DOWN the hub condenses (tighter padding, smaller Post circle)
//  but keeps every word (critique N4). Reduced motion: no animation, and
//  it never condenses. It steps away while a screen's own bottom action
//  bar (Apply / Call on a job) is showing.
import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion, useReducedMotion } from "motion/react";
import { useTranslation } from "react-i18next";
import { Compass, Store, Plus, Activity, CircleUserRound, type LucideIcon } from "lucide-react";
import { useHost } from "@/app/host/HostProvider";
import { useWaiting } from "@/app/hooks/waiting";

type Dest = { href: string; labelKey: string; icon: LucideIcon };

const DESTINATIONS: Dest[] = [
  { href: "/", labelKey: "nav.discover", icon: Compass },
  { href: "/businesses", labelKey: "nav.businesses", icon: Store },
  { href: "/opportunities/new", labelKey: "nav.post", icon: Plus },
  { href: "/activity", labelKey: "nav.activity", icon: Activity },
  { href: "/profile", labelKey: "nav.profile", icon: CircleUserRound },
];

/** Which way the page should slide when moving from the current tab to `href`. */
function tabDirection(pathname: string, href: string): "vy-tab-right" | "vy-tab-left" {
  const from = DESTINATIONS.findIndex((d) => isActive(pathname, d.href));
  const to = DESTINATIONS.findIndex((d) => d.href === href);
  return from === -1 || to >= from ? "vy-tab-right" : "vy-tab-left";
}

// Every screen belongs to one tab, so the bar always says where you are.
const HOME_OF: Record<string, string[]> = {
  "/": ["/opportunities", "/outcomes", "/help-now"],
  "/businesses": ["/listings", "/partnerships/new"],
  "/opportunities/new": ["/post"],
  "/activity": ["/enquiries", "/contracts", "/partnerships", "/paid-on-time", "/payments"],
  "/profile": ["/credits", "/promotions", "/boost", "/campaigns", "/workspace", "/privacy", "/moderation", "/listings/new", "/admin"],
};
const under = (pathname: string, base: string) => pathname === base || pathname.startsWith(base + "/");

/** The tab a screen belongs to: the longest matching path wins. */
function tabOf(pathname: string): string | null {
  // Who applied to your own post is work in progress, not browsing.
  if (/^\/opportunities\/[^/]+\/applicants/.test(pathname)) return "/activity";
  let best: string | null = pathname === "/" ? "/" : null, length = 0;
  for (const [tab, more] of Object.entries(HOME_OF))
    for (const base of tab === "/" ? more : [tab, ...more])
      if (under(pathname, base) && base.length > length) [best, length] = [tab, base.length];
  return best;
}

function isActive(pathname: string, href: string) {
  return tabOf(pathname) === href;
}

export default function CommandHub() {
  const { t } = useTranslation("common");
  const pathname = usePathname();
  const waiting = useWaiting()?.total ?? 0;
  const badge = (href: string) =>
    href === "/activity" && waiting > 0 ? (
      <span className="vy-nav-count" key={waiting}>
        <span aria-hidden="true">{waiting > 9 ? "9+" : waiting}</span>
        <span className="vy-visually-hidden">{t("nav.waiting", { count: waiting })}</span>
      </span>
    ) : null;
  const reduce = useReducedMotion();
  // [Motion 2026-12] The highlight stretches like a drop while it travels to
  // the tab you tapped, then pulls back to its width. Not on first paint:
  // only a move should stretch.
  const [shownPath, setShownPath] = useState(pathname);
  const [moved, setMoved] = useState(false);
  if (shownPath !== pathname) {
    setShownPath(pathname);
    setMoved(true);
  }
  const { brand } = useHost();
  const [condensed, setCondensed] = useState(false);

  useEffect(() => {
    if (reduce) return;
    let last = window.scrollY;
    const on = () => {
      const y = window.scrollY;
      if (Math.abs(y - last) < 12) return;
      setCondensed(y > last && y > 120);
      last = y;
    };
    window.addEventListener("scroll", on, { passive: true });
    return () => window.removeEventListener("scroll", on);
  }, [reduce]);

  const post = DESTINATIONS[2];
  const others = DESTINATIONS.filter((d) => d !== post);

  return (
    <>
      <nav className="vy-rail" aria-label={t("nav.primary")}>
        <Link href={post.href} className="vy-rail-post" aria-current={isActive(pathname, post.href) ? "page" : undefined}>
          <Plus size={20} strokeWidth={2.25} aria-hidden="true" />
          {t(post.labelKey)}
        </Link>
        {others.map((d) => {
          const active = isActive(pathname, d.href);
          const I = d.icon;
          return (
            <Link key={d.href} href={d.href} className="vy-rail-link" aria-current={active ? "page" : undefined}>
              <span className="vy-rail-mark" aria-hidden="true">
                <I size={20} strokeWidth={active ? 2.1 : 1.75} />
              </span>
              {t(d.labelKey)}
              {badge(d.href)}
            </Link>
          );
        })}
        {brand.qualifier && (
          <p className="vy-rail-foot">
            {brand.name} · {brand.qualifier}
          </p>
        )}
      </nav>

      <div className="vy-hub-float">
        <motion.nav
          layout={!reduce}
          transition={{ type: "spring", stiffness: 420, damping: 36 }}
          className="vy-hub"
          data-condensed={condensed ? "" : undefined}
          aria-label={t("nav.primary")}
        >
          {DESTINATIONS.map((d) => {
            const active = isActive(pathname, d.href);
            const I = d.icon;
            const isPost = d === post;
            return (
              <Link
                key={d.href}
                href={d.href}
                // [Sweep 2026-12-22] design direction 7.9: switching tabs slides a
                // short way in the direction of the tapped tab ("fly, don't teleport").
                transitionTypes={active ? undefined : [tabDirection(pathname, d.href)]}
                className={isPost ? "vy-hub-item vy-hub-post" : "vy-hub-item"}
                aria-current={active ? "page" : undefined}
              >
                {/* The highlight glides from the old tab to the new one, so the
                    eye follows where you went (one shared element, not five). */}
                {active && !isPost && (
                  <motion.span
                    layoutId="vy-hub-pill"
                    className="vy-hub-pill"
                    aria-hidden="true"
                    initial={reduce || !moved ? false : { scaleX: 1, scaleY: 1 }}
                    animate={reduce || !moved ? { scaleX: 1, scaleY: 1 } : { scaleX: [1, 1.2, 1], scaleY: [1, 0.9, 1] }}
                    transition={
                      reduce
                        ? { duration: 0 }
                        : {
                            type: "spring",
                            stiffness: 520,
                            damping: 40,
                            scaleX: { duration: 0.36, times: [0, 0.35, 1], ease: ["easeOut", "easeInOut"] },
                            scaleY: { duration: 0.36, times: [0, 0.35, 1], ease: ["easeOut", "easeInOut"] },
                          }
                    }
                  />
                )}
                <span className="vy-hub-icon">
                  <I size={isPost ? 24 : 22} strokeWidth={isPost ? 2.25 : active ? 2.1 : 1.75} />
                  {badge(d.href)}
                </span>
                {/* [Critique N4] short per-language nav words, always shown (also
                    when condensed), wrapping to two lines — never clipped. */}
                <span className="vy-hub-label">{t(d.labelKey.replace("nav.", "nav.short."), { defaultValue: t(d.labelKey) })}</span>
              </Link>
            );
          })}
        </motion.nav>
      </div>
    </>
  );
}
