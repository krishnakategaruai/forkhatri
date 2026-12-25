'use client';

/* Header actions shared by the main screens, in the owner's fixed order:
 * [Search] · [People] · [Alerts bell with unread count] · [Profile avatar — always last].
 * Alerts are not a navigation destination; they live here. */

import { Bell, People, Search } from '@/components/EmojiIcons';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { getUnread, resolveMediaUrl } from '@/lib/api';
import { useIdentity } from '@/lib/identity';

export default function TopActions({ people = false, search = false }: { people?: boolean; search?: boolean }) {
  const { t } = useTranslation();
  const { identity, profile } = useIdentity();
  const pathname = usePathname();
  const [unread, setUnread] = useState(0);

  // Keyed on the member id, so a re-fetched identity for the same person doesn't ask for the count again.
  const memberId = identity?.member_id;
  useEffect(() => {
    if (!memberId) return;
    let alive = true;
    const tick = () => getUnread().then((r) => alive && setUnread(r.unread)).catch(() => undefined);
    tick();
    const id = setInterval(tick, 20000);
    return () => { alive = false; clearInterval(id); };
  }, [memberId, pathname]);

  const avatar = resolveMediaUrl(profile?.photo_url ?? identity?.avatar ?? null);

  return (
    <div className="row tacts" style={{ gap: 8 }}>
      {/* [ParentApp TR16] The way back to the ForKhatri hub lives beside the Milavn wordmark (home), in the
          profile settings sheet and in the desktop rail — not here, where it crowded the bell/avatar row. */}
      {search && (
        <Link href="/discover?mode=search" className="icon-btn" aria-label={t('home.modes.search')}><Search size={20} /></Link>
      )}
      {people && (
        <Link href="/people" className="icon-btn" aria-label={t('people.title')}><People size={20} /></Link>
      )}
      <Link href="/notifications" className="icon-btn bell" aria-label={unread > 0 ? `${t('nav.notifications')} · ${unread}` : t('nav.notifications')}>
        <Bell size={20} strokeWidth={1.8} aria-hidden="true" />
        {unread > 0 && <span className="bell__badge">{unread > 9 ? '9+' : unread}</span>}
      </Link>
      {identity && (
        <Link href="/me" className="avatar-btn" aria-label={t('nav.profile')} aria-current={pathname === '/me' ? 'page' : undefined}>
          {avatar ? <img className="avatar avatar--lg" src={avatar} alt="" /> : <span className="avatar avatar--lg avatar--none">{(identity.display_name ?? '').trim().charAt(0).toUpperCase() || '🙂'}</span>}
        </Link>
      )}
    </div>
  );
}
