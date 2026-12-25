'use client';

/* A small card at the end of Home (migration 060): members pass the "List your event" link to outside
 * organisers (an expo at HITEX, a festival, a workshop). WhatsApp first, the phone's share sheet, or copy. */

import Link from 'next/link';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { Glyph } from '@/components/Icons';
import { appUrl } from '@/lib/base-path';

export default function ListYourEvent() {
  const { t } = useTranslation();
  const [copied, setCopied] = useState(false);
  const url = typeof window !== 'undefined' ? appUrl('/list-event') : '';
  const text = t('listInvite.message', { url });

  const share = async () => {
    if (navigator.share) { try { await navigator.share({ text, url }); } catch { /* cancelled */ } return; }
    try { await navigator.clipboard.writeText(text); setCopied(true); setTimeout(() => setCopied(false), 2000); } catch { /* blocked */ }
  };

  return (
    <section className="lye fade-in" aria-labelledby="lye-title">
      <span className="lye__emo" aria-hidden="true"><Glyph e="🎪" /></span>
      <div className="grow stack" style={{ gap: 4, minWidth: 0 }}>
        <h2 id="lye-title" className="hm-h">{t('listInvite.title')}</h2>
        <p className="caption" style={{ margin: 0 }}>{t('listInvite.body')}</p>
        <div className="row" style={{ gap: 8, flexWrap: 'wrap', marginTop: 6 }}>
          <a className="btn btn--secondary btn--sm" href={`https://wa.me/?text=${encodeURIComponent(text)}`} target="_blank" rel="noopener noreferrer">{t('listInvite.whatsapp')}</a>
          <button type="button" className="btn btn--ghost btn--sm" onClick={share}>{copied ? t('listInvite.copied') : t('listInvite.share')}</button>
          <Link href="/list-event" className="link caption" style={{ alignSelf: 'center' }}>{t('listInvite.open')} ›</Link>
        </div>
      </div>
    </section>
  );
}
