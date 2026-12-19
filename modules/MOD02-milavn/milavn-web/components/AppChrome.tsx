'use client';

/* The persistent shell: routing guard (FR076 launch routing), offline banner
 * (FR084), and the floating nav (FR083). Chromeless on welcome/onboarding/
 * public pages — a nav bar implies places you can go before you can go anywhere. */

import { usePathname, useRouter } from 'next/navigation';
import { useEffect, ViewTransition } from 'react';
import { useTranslation } from 'react-i18next';

import OfflineBanner from '@/components/OfflineBanner';
import SideNav from '@/components/SideNav';
import { ErrorState } from '@/components/States';
import TabBar from '@/components/TabBar';
import { api } from '@/lib/api';
import { appUrl } from '@/lib/base-path';
import { useIdentity } from '@/lib/identity';
import { safeNext } from '@/lib/first-run';
import { goToEntrance } from '@/lib/platform';
import { followSystemTheme } from '@/lib/theme';
import { MilavnWordmark } from '@/components/MilavnMark';

const CHROMELESS_PREFIXES = ['/welcome', '/onboarding', '/a/', '/list-event', '/create', '/organizer/', '/admin', '/chats/', '/pay/'];
// On a wide screen the rail stays for everything except the launch/onboarding flow, so a person never loses their way.
const RAILLESS_PREFIXES = ['/welcome', '/onboarding'];

/** Create (not Edit) opened by a member with no Milavn place yet. */
function isNewOrganiserCreate(pathname: string): boolean {
  return pathname === '/create' && (typeof window === 'undefined' || !new URLSearchParams(window.location.search).has('edit'));
}

export default function AppChrome({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { ready, identity, profile, unavailable, reload } = useIdentity();
  const { t } = useTranslation();

  // [060] "List your event" is open to outside organisers who have no account.
  const isPublic = pathname.startsWith('/a/') || pathname === '/list-event';
  const chromeless = CHROMELESS_PREFIXES.some((p) => pathname.startsWith(p));
  const railless = RAILLESS_PREFIXES.some((p) => pathname.startsWith(p)) || (!identity && isPublic);

  // Appearance (UX17) is applied before first paint by the inline script in
  // app/layout.tsx; here Milavn keeps following the device while "System" is chosen.
  useEffect(() => followSystemTheme(), []);

  // Presence heartbeat (chat: "active now"): a timestamp, never a location.
  // Keyed on the member id: a fresh identity object for the same person must not start a second heartbeat.
  const memberId = identity?.member_id;
  useEffect(() => {
    if (!memberId) return;
    let alive = true;
    const beat = () => { if (alive) api('/presence', { body: {} }).catch(() => undefined); };
    beat();
    const id = setInterval(beat, 30000);
    return () => { alive = false; clearInterval(id); };
  }, [memberId]);

  useEffect(() => {
    if (!ready || isPublic || unavailable) return;
    // [ParentApp TR16] Signed out → the ForKhatri entrance signs the person in and returns them here.
    // /welcome is the old launch screen: come back to Milavn's home, not to it.
    if (!identity) goToEntrance(pathname === '/welcome' ? appUrl('/') : undefined);
    // A moderator works the console without a participant profile (UX20 is operations-facing).
    // [2026-10-06 first-run redesign] The first run remembers where the member was going (a shared circle
    // link, a search, a hub request) and returns them there. A new organiser opening Create goes straight
    // to it: the event's own place can become their home area, but only when they confirm it (Q3).
    else if (profile === null && pathname !== '/onboarding' && !pathname.startsWith('/admin') && !isNewOrganiserCreate(pathname)) {
      const here = `${pathname}${typeof window !== 'undefined' ? window.location.search : ''}`;
      router.replace(here === '/' ? '/onboarding' : `/onboarding?next=${encodeURIComponent(here)}`);
    } else if (profile && (pathname === '/welcome' || pathname === '/onboarding')) {
      const next = pathname === '/onboarding' && typeof window !== 'undefined' ? safeNext(new URLSearchParams(window.location.search).get('next')) : null;
      router.replace(next ?? '/');
    }
  }, [ready, identity, profile, pathname, router, isPublic, unavailable]);

  if (ready && unavailable && !isPublic) {
    return (
      <div className="shell shell--chromeless shell--railless">
        <div className="splash">
          <MilavnWordmark height={48} />
          <ErrorState message={t('platform.unavailable')} onRetry={() => void reload()} />
        </div>
      </div>
    );
  }

  // Signed out on a member-only page: hold the splash while the entrance loads, never flash member UI.
  // Railless too: on a wide screen the shell is a two-column grid and the splash would sit in the rail column.
  if ((!ready || !identity) && !isPublic) {
    return (
      <div className="shell shell--chromeless shell--railless" aria-busy="true">
        <div className="splash">
          <MilavnWordmark height={56} animate />
          <p className="caption">{t('app.tagline')}</p>
        </div>
      </div>
    );
  }

  return (
    <div className={`${chromeless ? 'shell shell--chromeless' : 'shell'}${railless ? ' shell--railless' : ''}`}>
      {!railless && <SideNav />}
      <div className="shell__content">
        <OfflineBanner />
        {/* Screen changes cross-fade and rise (milavn.css §6); the nav and rail stay put. */}
        <ViewTransition default="mv-page">{children}</ViewTransition>
      </div>
      {!chromeless && <TabBar />}
    </div>
  );
}
