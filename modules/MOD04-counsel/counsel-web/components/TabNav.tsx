"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef } from "react";
import { Glide } from "@/components/motion";

/** Section tabs. On a phone they scroll sideways, and the open one is brought into view (sideways only, never the page). */
export function TabNav({ tabs, label }: { tabs: { href: string; label: string }[]; label: string }) {
  const path = usePathname();
  const root = tabs[0].href;
  const nav = useRef<HTMLElement>(null);
  useEffect(() => {
    const el = nav.current, on = el?.querySelector<HTMLElement>('[aria-current="page"]');
    if (el && on) el.scrollLeft = on.offsetLeft - (el.clientWidth - on.offsetWidth) / 2;
  }, [path]);
  return (
    <nav ref={nav} className="tabs" aria-label={label}>
      <Glide />
      {tabs.map((x) => <Link key={x.href} href={x.href} aria-current={path === x.href || (x.href !== root && path.startsWith(`${x.href}/`)) ? "page" : undefined}>{x.label}</Link>)}
    </nav>
  );
}
