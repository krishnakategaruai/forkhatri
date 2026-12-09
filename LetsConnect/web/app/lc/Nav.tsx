"use client";

// The shell: one top bar (Work, People, Activity; Post; alerts; account) and,
// on phones, a bottom tab bar. There is no side rail.
import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useTranslation } from "react-i18next";
import { Activity, Briefcase, CircleUserRound, Plus, Users, type LucideIcon } from "lucide-react";
import { useSdk } from "@/lib/sdk/react";
import type { Regions } from "@/lib/sdk/domains/accounts";
import { useAccount } from "@/lib/account";
import { usePopoverDismiss } from "@/lib/usePopoverDismiss";
import LanguageSwitcher from "@/app/components/LanguageSwitcher";
import NotificationBell from "@/app/components/NotificationBell";

/** Two open rings that overlap: two people, one shared part. */
export function Mark({ size = 26 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <circle cx="12" cy="16" r="8.5" stroke="currentColor" strokeWidth="3.4" />
      <circle cx="20" cy="16" r="8.5" stroke="var(--brand)" strokeWidth="3.4" />
    </svg>
  );
}

const TABS: { href: string; key: string; icon: LucideIcon }[] = [
  { href: "/", key: "nav.work", icon: Briefcase },
  { href: "/businesses", key: "nav.people", icon: Users },
  { href: "/activity", key: "nav.activity", icon: Activity },
];

function active(pathname: string, href: string) {
  if (href === "/") return pathname === "/" || pathname.startsWith("/opportunities");
  return pathname === href || pathname.startsWith(href + "/") || (href === "/businesses" && pathname.startsWith("/listings/") && pathname !== "/listings/mine");
}

function AccountMenu() {
  const { t } = useTranslation("lc");
  const sdk = useSdk();
  const { account, setAccount, signOut } = useAccount();
  const [open, setOpen] = useState(false);
  const [regions, setRegions] = useState<Regions | null>(null);
  const [failed, setFailed] = useState(false);
  const ref = usePopoverDismiss<HTMLDivElement>(open, () => setOpen(false));

  useEffect(() => {
    if (open && !regions) sdk.account.regions().then(setRegions).catch(() => setFailed(true));
  }, [open, regions, sdk]);

  async function run(fn: () => Promise<void>) {
    setFailed(false);
    try {
      await fn();
    } catch {
      setFailed(true);
    }
  }

  return (
    <div className="lc-account" ref={ref}>
      <button type="button" className="lc-avatar" aria-expanded={open} aria-label={t("nav.account")} onClick={() => setOpen((o) => !o)}>
        {account.name.trim().charAt(0).toUpperCase()}
      </button>
      {open && (
        <div className="lc-menu">
          <div className="lc-menu-who"><strong>{account.name}</strong><span>{account.email}</span></div>
          <Link href="/profile" onClick={() => setOpen(false)}>{t("nav.profile")}</Link>
          <Link href="/contracts" onClick={() => setOpen(false)}>{t("nav.contracts")}</Link>
          <label>{t("nav.currency")}
            <select value={account.currency} disabled={!regions} onChange={(e) => void run(async () => setAccount(await sdk.account.update({ currency: e.target.value })))}>
              {(regions?.currencies ?? [{ code: account.currency, symbol: "" }]).map((c) => <option key={c.code} value={c.code}>{c.code}</option>)}
            </select>
          </label>
          {failed && <p className="vy-error" role="alert">{t("nav.failed")}</p>}
          <button type="button" onClick={() => void run(signOut)}>{t("nav.signOut")}</button>
        </div>
      )}
    </div>
  );
}

export function TopNav() {
  const { t } = useTranslation("lc");
  const pathname = usePathname();
  return (
    <header className="lc-top">
      <Link href="/" className="lc-brand"><Mark /> <span>LetsConnect</span></Link>
      <nav aria-label={t("nav.main")}>
        {TABS.map((d) => <Link key={d.href} href={d.href} aria-current={active(pathname, d.href) ? "page" : undefined}>{t(d.key)}</Link>)}
      </nav>
      <div className="lc-top-end">
        <Link href="/post" className="vy-btn vy-btn-primary lc-post"><Plus size={18} strokeWidth={2.4} aria-hidden="true" /> {t("nav.post")}</Link>
        <LanguageSwitcher />
        <NotificationBell />
        <AccountMenu />
      </div>
    </header>
  );
}

export function BottomTabs() {
  const { t } = useTranslation("lc");
  const pathname = usePathname();
  const items = [TABS[0], TABS[1], { href: "/post", key: "nav.post", icon: Plus }, TABS[2], { href: "/profile", key: "nav.profile", icon: CircleUserRound }];
  return (
    <nav className="lc-tabs vy-hub-float" aria-label={t("nav.main")}>
      {items.map((d) => {
        const I = d.icon;
        return (
          <Link key={d.href} href={d.href} aria-current={active(pathname, d.href) ? "page" : undefined}>
            <I size={22} strokeWidth={1.9} aria-hidden="true" />
            {t(d.key)}
          </Link>
        );
      })}
    </nav>
  );
}
