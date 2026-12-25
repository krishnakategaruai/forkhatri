'use client';

/* Navigation on a wide screen (≥ 900px): one slim bar over the page, in words. On Home it lies on the opening
 * photograph and turns solid once the photograph has scrolled away (system.css). Phones keep the tab bar.
 * [25 Dec 2026] Replaces the left rail, which made Milavn look like office software. */

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useState } from 'react';
import { createPortal } from 'react-dom';
import { useTranslation } from 'react-i18next';

import MakeSheet from '@/components/MakeSheet';
import { MilavnWordmark } from '@/components/MilavnMark';
import { TABS } from '@/components/TabBar';
import TopActions from '@/components/TopActions';
import { FORKHATRI_ENTRANCE_URL } from '@/lib/platform';

export default function SideNav() {
  const pathname = usePathname();
  const [make, setMake] = useState(false);
  const { t } = useTranslation();
  return (
    <header className="tnav">
      <div className="tnav__in">
        <span className="tnav__brand">
          {/* [ParentApp TR16] Milavn is one module inside ForKhatri: a persistent way back to the hub (a zone link, so a plain <a>). */}
          <a href={`${FORKHATRI_ENTRANCE_URL}/`} className="tnav__hub" aria-label={t('platform.backToHub')}>‹ {t('platform.hub')}</a>
          <Link href="/" aria-label={t('app.name')}><MilavnWordmark height={28} label={t('app.name')} /></Link>
        </span>
        <nav aria-label="Primary">
          {/* Profile is the avatar at the far right. */}
          {TABS.filter((tab) => tab.key !== 'profile').map((tab) => (
            <Link key={tab.href} href={tab.href} aria-current={(tab.href === '/' ? pathname === '/' : pathname.startsWith(tab.href)) ? 'page' : undefined}>{t(`nav.${tab.key}`)}</Link>
          ))}
          <Link href="/classes" aria-current={pathname.startsWith('/classes') ? 'page' : undefined}>{t('classes.title')}</Link>
        </nav>
        <span className="tnav__end">
          <button type="button" className="tnav__make" onClick={() => setMake(true)}>{t('home.makeSomething')}</button>
          <TopActions search people />
        </span>
      </div>
      {make && createPortal(<MakeSheet onClose={() => setMake(false)} />, document.body)}
    </header>
  );
}
