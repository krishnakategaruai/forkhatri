'use client';

/* People discovery (FR042-FR045 · UX14 · UI14): a plain list, every person
 * with a real reason, no swipe/match, activity-framed copy only. Block is on
 * the person's own page (FR062), where it asks first: here it was the one
 * button on every row and blocked at a single tap. */

import Link from 'next/link';
import { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { EmptyState, ErrorState, Toast } from '@/components/States';
import TopActions from '@/components/TopActions';
import { api, ApiError, resolveMediaUrl } from '@/lib/api';

type Person = { member_id: string; display_name: string; avatar: string | null; reason: string; reason_kind: string; location_label: string | null; reputation: string[] };
type Connection = { member_id: string; display_name: string; avatar: string | null; title: string };
type FreeNow = { member_id: string; display_name: string; avatar: string | null; until: string; locality: string | null; note: string | null };

export default function PeoplePage() {
  const { t } = useTranslation();
  const [people, setPeople] = useState<Person[] | null>(null);
  const [connections, setConnections] = useState<Connection[]>([]); // FR106 — mutual only, private to the two
  // [FR119] Who from my circles is free at the moment, and whether I am.
  const [freeNow, setFreeNow] = useState<{ mine: { until: string } | null; people: FreeNow[] }>({ mine: null, people: [] });
  const [error, setError] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const load = useCallback(() => {
    setError(false);
    api<Person[]>('/people/suggestions').then(setPeople).catch(() => setError(true));
    api<Connection[]>('/people/connections').then(setConnections).catch(() => setConnections([]));
    api<{ mine: { until: string } | null; people: FreeNow[] }>('/people/free-now').then(setFreeNow).catch(() => setFreeNow({ mine: null, people: [] }));
  }, []);
  useEffect(load, [load]);

  const setFree = async (minutes: number | null) => {
    try {
      if (minutes === null) await api('/people/free-now', { method: 'DELETE' });
      else await api('/people/free-now', { body: { minutes } });
      load();
    } catch (e) { setToast(e instanceof ApiError ? e.message : t('state.error')); }
  };

  return (
    <>
      <header className="topbar"><h1>{t('people.title')}</h1><TopActions /></header>
      <main className="screen">
        <p className="caption" style={{ margin: 0 }}>{t('people.body')}</p>
        <section className="card stack" style={{ gap: 8 }}>
          <div className="row row--between">
            <b>{t('free.title')}</b>
            {freeNow.mine ? (
              <button className="link" onClick={() => setFree(null)}>{t('free.stop')}</button>
            ) : (
              <button className="btn btn--secondary btn--sm" onClick={() => setFree(120)}>{t('free.iAm')}</button>
            )}
          </div>
          {freeNow.people.length === 0 ? (
            <span className="caption">{t('free.nobody')}</span>
          ) : (
            freeNow.people.map((f) => (
              <Link key={f.member_id} href={`/p/${f.member_id}`} className="row" style={{ gap: 12 }}>
                {f.avatar ? <img loading="lazy" decoding="async" className="avatar" src={resolveMediaUrl(f.avatar) ?? ''} alt="" /> : <span className="avatar" />}
                <span className="grow"><b>{f.display_name}</b><br /><span className="caption">{[f.locality, f.note].filter(Boolean).join(' · ')}</span></span>
              </Link>
            ))
          )}
        </section>

        {connections.length > 0 && (
          <section className="stack" style={{ gap: 8 }}>
            <span className="label">{t('meet.connectionsTitle')}</span>
            {connections.map((c) => (
              <Link key={c.member_id} href={`/p/${c.member_id}`} className="lrow fade-in" style={{ gap: 12 }}>
                {c.avatar ? <img loading="lazy" decoding="async" className="avatar avatar--lg" src={resolveMediaUrl(c.avatar) ?? ''} alt="" /> : <span className="avatar avatar--lg" />}
                <div className="grow">
                  <div className="title">{c.display_name}</div>
                  <div className="whyline">✦ {t('meet.after', { title: c.title })}</div>
                </div>
              </Link>
            ))}
          </section>
        )}
        {error && <ErrorState onRetry={load} />}
        {!people && !error && <div className="stack">{[0, 1, 2].map((i) => <div key={i} className="sk" style={{ height: 72 }} />)}</div>}
        {people && people.length === 0 && <EmptyState message={t('people.empty')} />}
        {people && people.length > 0 && (
          <div className="ppl">
            {people.map((p) => (
              <Link key={p.member_id} href={`/p/${p.member_id}`} className="lrow lrow--tap fade-in" style={{ gap: 12 }}>
                {p.avatar ? <img loading="lazy" decoding="async" className="avatar avatar--lg" src={resolveMediaUrl(p.avatar) ?? ''} alt="" /> : <span className="avatar avatar--lg avatar--none" aria-hidden="true">{p.display_name.trim().charAt(0).toUpperCase()}</span>}
                <span className="grow">
                  <span className="title" style={{ display: 'block' }}>{p.display_name}</span>
                  <span className="whyline" style={{ display: 'block' }}>✦ {p.reason}</span>
                  <span className="caption">{[p.location_label, ...p.reputation].filter(Boolean).join(' · ')}</span>
                </span>
                <span className="muted" aria-hidden="true">›</span>
              </Link>
            ))}
          </div>
        )}
      </main>
      <Toast text={toast} />
    </>
  );
}
