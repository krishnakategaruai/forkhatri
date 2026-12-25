'use client';

/* Samaj reviewers' side of "List your event" (migration 060): events outside organisers sent in. Each shows
 * everything they gave (contact included, reviewers only) and plans already in Milavn with a similar name
 * around the same dates. Approve (it becomes a public plan; an expo or festival can be featured as a main
 * event), send back with a note, or reject with a reason. */

import Link from 'next/link';
import { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { Glyph } from '@/components/Icons';
import { EmptyState, ErrorState, Toast } from '@/components/States';
import { api, ApiError, resolveMediaUrl } from '@/lib/api';
import { formatRelative, formatWhen } from '@/lib/format';

type Listing = {
  id: string; status: string; title: string; event_format: string; description: string | null; time_start: string; time_end: string | null;
  daily_hours: string | null; venue_name: string; venue_address: string | null; locality_city: string; locality_locality: string | null;
  is_free: boolean; price_note: string | null; ticket_url: string | null; cover_image_url: string | null; organiser_name: string;
  organiser_phone: string; organiser_email: string | null; featured: boolean; review_note: string | null; created_at: string;
  occurrence_id: string | null; similar: { id: string; title: string; time_start: string; slug: string }[];
};
const STATUSES = ['pending', 'approved', 'returned', 'rejected'] as const;

export default function ListingReview() {
  const { t, i18n } = useTranslation();
  const [status, setStatus] = useState<string>('pending');
  const [items, setItems] = useState<Listing[] | null>(null);
  const [error, setError] = useState(false);
  const [notes, setNotes] = useState<Record<string, string>>({});
  const [feature, setFeature] = useState<Record<string, boolean>>({});
  const [busy, setBusy] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);

  const load = useCallback(() => {
    setError(false); setItems(null);
    api<Listing[]>(`/milavn/admin/listings?status_filter=${status}`).then(setItems).catch(() => setError(true));
  }, [status]);
  useEffect(load, [load]);

  const decide = async (l: Listing, decision: 'approve' | 'return' | 'reject') => {
    setBusy(l.id);
    try {
      await api(`/milavn/admin/listings/${l.id}/decision`, { body: { decision, note: notes[l.id] ?? null, featured: !!(feature[l.id] ?? l.featured) } });
      setToast(t(`listReview.done.${decision}`));
      load();
    } catch (e) { setToast(e instanceof ApiError ? e.message : t('state.error')); }
    finally { setBusy(null); setTimeout(() => setToast(null), 2500); }
  };

  return (
    <>
      <div className="chips chips--scroll">{STATUSES.map((s) => <button key={s} className="chip chip--sm" aria-pressed={status === s} onClick={() => setStatus(s)}>{t(`listReview.status.${s}`)}</button>)}</div>
      {error && <ErrorState onRetry={load} />}
      {items && items.length === 0 && <EmptyState message={t('listReview.empty')} />}
      {items && items.map((l) => {
        const cover = resolveMediaUrl(l.cover_image_url);
        const canFeature = true;
        const note = notes[l.id] ?? '';
        return (
          <article key={l.id} className="card lrv">
            {cover && <img loading="lazy" decoding="async" className="lrv__pic" src={cover} alt="" />}
            <div className="stack" style={{ gap: 6, padding: 16 }}>
              <span className="caption">{t(`evt.format.${l.event_format}`)} · {formatRelative(l.created_at)}</span>
              <h2 className="h2" style={{ margin: 0 }}>{l.title}</h2>
              <span><Glyph e="📅" /> {formatWhen(l.time_start, i18n.language)}{l.time_end ? ` → ${formatWhen(l.time_end, i18n.language)}` : ''}{l.daily_hours ? ` · ${l.daily_hours}` : ''}</span>
              <span><Glyph e="📍" /> {[l.venue_name, l.venue_address, l.locality_locality, l.locality_city].filter(Boolean).join(', ')}</span>
              <span><Glyph e="🎟" /> {l.is_free ? t('listEvent.free') : (l.price_note || t('listEvent.paid'))}{l.ticket_url ? <> · <a className="link" href={l.ticket_url} target="_blank" rel="noopener noreferrer">{t('listReview.ticketLink')}</a></> : null}</span>
              {l.description && <p style={{ margin: 0, whiteSpace: 'pre-line' }}>{l.description}</p>}
              <div className="lrv__who">
                <b>{l.organiser_name}</b>
                <span className="caption"><Glyph e="📞" /> <a className="link" href={`tel:${l.organiser_phone}`}>{l.organiser_phone}</a>{l.organiser_email ? <> · <Glyph e="✉" /> <a className="link" href={`mailto:${l.organiser_email}`}>{l.organiser_email}</a></> : null}</span>
              </div>
              {l.similar.length > 0 && (
                <div className="lrv__similar">
                  <b>{t('listReview.similar')}</b>
                  {l.similar.map((s) => <Link key={s.id} className="link caption" href={`/a/${s.slug}`}>{s.title} · {formatWhen(s.time_start, i18n.language)}</Link>)}
                </div>
              )}
              {l.review_note && <p className="caption" style={{ margin: 0 }}><Glyph e="📝" /> {l.review_note}</p>}
              {l.status === 'pending' && (
                <>
                  {canFeature && (
                    <label className="row" style={{ gap: 8 }}>
                      <input type="checkbox" checked={feature[l.id] ?? false} onChange={(e) => setFeature((f) => ({ ...f, [l.id]: e.target.checked }))} />
                      <span>{t('listReview.feature')}</span>
                    </label>
                  )}
                  <label className="field" style={{ margin: 0 }}>
                    <span className="field__label">{t('listReview.note')}</span>
                    <textarea className="field__input" rows={2} maxLength={500} value={note} onChange={(e) => setNotes((n) => ({ ...n, [l.id]: e.target.value }))} placeholder={t('listReview.notePh')} />
                  </label>
                  <div className="row" style={{ gap: 8, flexWrap: 'wrap' }}>
                    <button className="btn btn--primary grow" disabled={busy === l.id} onClick={() => decide(l, 'approve')}>{t('listReview.approve')}</button>
                    <button className="btn btn--secondary" disabled={busy === l.id || !note.trim()} onClick={() => decide(l, 'return')}>{t('listReview.return')}</button>
                    <button className="btn btn--danger-outline" disabled={busy === l.id || !note.trim()} onClick={() => decide(l, 'reject')}>{t('listReview.reject')}</button>
                  </div>
                </>
              )}
              {l.status === 'approved' && canFeature && (
                <button className="btn btn--secondary btn--sm" style={{ alignSelf: 'flex-start' }} disabled={busy === l.id} onClick={() => { setFeature((f) => ({ ...f, [l.id]: !l.featured })); void api(`/milavn/admin/listings/${l.id}/decision`, { body: { decision: 'approve', featured: !l.featured } }).then(load).catch((e) => setToast(e instanceof ApiError ? e.message : t('state.error'))); }}>
                  {l.featured ? t('listReview.unfeature') : t('listReview.feature')}
                </button>
              )}
            </div>
          </article>
        );
      })}
      <Toast text={toast} />
    </>
  );
}
