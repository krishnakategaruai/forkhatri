'use client';

/* Desktop navigation rail (≥ 900px). The phone keeps the floating tab bar; on a
 * wide screen the same five destinations live in a left rail with the brand,
 * the primary "Make something happen" action and the signed-in person, so the
 * app reads as a product on a laptop rather than a phone column in a void. */

import { MilavnWordmark } from '@/components/MilavnMark';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useState } from 'react';
import { createPortal } from 'react-dom';
import { useTranslation } from 'react-i18next';

import MakeSheet from '@/components/MakeSheet';
import { TABS } from '@/components/TabBar';
import { ChevronLeft } from 'lucide-react';
import { LayoutGrid, People } from '@/components/EmojiIcons';
import { resolveMediaUrl } from '@/lib/api';
import { useIdentity } from '@/lib/identity';
import { FORKHATRI_ENTRANCE_URL } from '@/lib/platform';

export default function SideNav() {
  const pathname = usePathname();
  const [make, setMake] = useState(false);
  const { t } = useTranslation();
  const { identity, profile } = useIdentity();
  const activeIndex = TABS.findIndex((tab) => (tab.href === '/' ? pathname === '/' : pathname.startsWith(tab.href)));

  return (
    <aside className="sidenav" aria-label="Primary">
      {/* [ParentApp TR16] Milavn is one module inside ForKhatri: a persistent way back to the hub (a zone link, so a plain <a>). */}
      <a href={`${FORKHATRI_ENTRANCE_URL}/`} className="hub-link" aria-label={t('platform.backToHub')}>
        <ChevronLeft size={16} strokeWidth={2} aria-hidden="true" />
        <LayoutGrid size={15} strokeWidth={2} aria-hidden="true" />
        <span>{t('platform.hub')}</span>
      </a>
      <Link href="/" className="sidenav__brand">
        {/* The mark's M is the first letter: the two people, then "ilavn", reads Milavn. */}
        <span><MilavnWordmark height={34} animate label={t('app.name')} /><span className="caption" style={{ display: 'block', marginTop: 4 }}>{t('app.tagline')}</span></span>
      </Link>
      <button type="button" onClick={() => setMake(true)} className="btn btn--primary btn--glow sidenav__cta"><span aria-hidden="true">＋</span> {t('home.makeSomething')}</button>
      {make && createPortal(<MakeSheet onClose={() => setMake(false)} />, document.body)}
      <nav className="sidenav__list">
        {TABS.map((tab, i) => {
          const active = i === activeIndex;
          return (
            <Link key={tab.href} href={tab.href} className="sidenav__item" aria-current={active ? 'page' : undefined}>
              {tab.icon(active)}
              <span className="grow">{t(`nav.${tab.key}`)}</span>
            </Link>
          );
        })}
        <Link href="/people" className="sidenav__item" aria-current={pathname.startsWith('/people') ? 'page' : undefined}>
          <People size={22} />
          <span className="grow">{t('people.title')}</span>
        </Link>
      </nav>
      {identity && (
        <Link href="/me" className="sidenav__me">
          {profile?.photo_url || identity.avatar ? <img className="avatar avatar--lg" src={resolveMediaUrl(profile?.photo_url ?? identity.avatar) ?? ''} alt="" /> : <span className="avatar avatar--lg" />}
          <span className="grow truncate"><b className="truncate" style={{ display: 'block' }}>{identity.display_name}</b><span className="caption">{profile?.locality_locality ?? profile?.locality_city ?? `@${identity.handle}`}</span></span>
        </Link>
      )}
    </aside>
  );
}
