'use client';

/* Calendar (FR026-FR029 · UX10 · UI10): Mine, Community, and one circle's.
 * [25 Dec 2026] A calendar is for scanning, so it is an agenda, not a stack of photos: two weeks
 * across the top with a dot on every day that has a plan (tap one to go to it), then each day with
 * its plans as single lines. An empty calendar says where plans come from and leads there. */

import { useRouter } from 'next/navigation';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { Glyph } from '@/components/Icons';
import AgendaRow from '@/components/AgendaRow';
import TopActions from '@/components/TopActions';
import { ErrorState } from '@/components/States';
import { api, type Card, type Circle } from '@/lib/api';
import { intlLocale } from '@/lib/format';

type Tab = 'personal' | 'community' | 'circle';
const DAY = 86400000;
const IST = 'Asia/Kolkata';
const dayKey = (d: Date) => new Intl.DateTimeFormat('en-CA', { timeZone: IST }).format(d);

export default function CalendarPage() {
  const { t, i18n } = useTranslation();
  const router = useRouter();
  const [tab, setTab] = useState<Tab>('personal');
  const [circles, setCircles] = useState<Circle[]>([]);
  const [circleId, setCircleId] = useState<string>('');
  const [cards, setCards] = useState<Card[] | null>(null);
  const [error, setError] = useState(false);
  const loc = intlLocale(i18n.language);

  useEffect(() => { api<Circle[]>('/circles/mine').then((c) => { setCircles(c); if (c[0]) setCircleId((v) => v || c[0].id); }).catch(() => undefined); }, []);

  const load = useCallback(() => {
    setError(false); setCards(null);
    const path = tab === 'personal' ? '/calendar/personal' : tab === 'community' ? '/calendar/community' : circleId ? `/calendar/circle/${circleId}` : null;
    if (!path) { setCards([]); return; }
    let live = true;
    api<Card[]>(path).then((c) => { if (live) setCards(c); }).catch(() => { if (live) setError(true); });
    return () => { live = false; };
  }, [tab, circleId]);
  useEffect(load, [load]);

  const grouped = useMemo(() => {
    const m = new Map<string, Card[]>();
    [...(cards ?? [])].sort((a, b) => a.time_start.localeCompare(b.time_start)).forEach((c) => { const k = dayKey(new Date(c.time_start)); m.set(k, [...(m.get(k) ?? []), c]); });
    return m;
  }, [cards]);
  const [days] = useState(() => Array.from({ length: 14 }, (_, i) => new Date(Date.now() + i * DAY)));
  const today = dayKey(days[0]);
  const tomorrow = dayKey(days[1]);
  const fmt = (d: Date, o: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat(loc, { timeZone: IST, ...o }).format(d);
  const goTo = (k: string) => document.getElementById(`day-${k}`)?.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });

  return (
    <>
      <header className="topbar"><h1>{t('calendar.title')}</h1><TopActions /></header>
      <main className="screen cal">
        <div className="toggle" role="tablist">
          {(['personal', 'community', 'circle'] as Tab[]).map((k) => <button key={k} role="tab" aria-pressed={tab === k} aria-selected={tab === k} onClick={() => setTab(k)}>{t(`calendar.${k}`)}</button>)}
        </div>
        {tab === 'circle' && circles.length > 0 && (
          <div className="chips chips--scroll" role="radiogroup" aria-label={t('calendar.circle')}>
            {circles.map((c) => <button key={c.id} type="button" className="chip chip--sm" role="radio" aria-checked={circleId === c.id} aria-pressed={circleId === c.id} onClick={() => setCircleId(c.id)}>{c.name}</button>)}
          </div>
        )}

        <div className="cal__strip" aria-label={t('calendar.twoWeeks')} role="group">
          {days.map((d) => {
            const k = dayKey(d);
            const n = grouped.get(k)?.length ?? 0;
            return (
              <button key={k} type="button" data-today={k === today || undefined} data-has={n > 0 || undefined} disabled={n === 0} onClick={() => goTo(k)}
                aria-label={`${fmt(d, { weekday: 'long', day: 'numeric', month: 'long' })}: ${t('calendar.plans', { count: n })}`}>
                <small>{fmt(d, { weekday: 'short' })}</small><b>{fmt(d, { day: 'numeric' })}</b><i aria-hidden="true">{Array.from({ length: Math.min(n, 3) }, (_, i) => <u key={i} />)}</i>
              </button>
            );
          })}
        </div>

        {error && <ErrorState onRetry={load} />}
        {!cards && !error && <div className="stack" aria-busy="true">{[0, 1, 2].map((i) => <div key={i} className="sk" style={{ height: 84 }} />)}</div>}
        {cards && cards.length === 0 && (
          <section className="emptyway">
            <span className="emptyway__emo" aria-hidden="true"><Glyph e="🗓" /></span>
            <b>{t(tab === 'circle' ? 'calendar.emptyCircleTitle' : 'calendar.emptyTitle')}</b>
            <span>{t(tab === 'personal' ? 'calendar.empty' : tab === 'community' ? 'calendar.emptyCommunity' : circles.length ? 'calendar.emptyCircle' : 'circles.emptyMine')}</span>
            {tab === 'circle' && circles.length === 0
              ? <button className="btn btn--primary" onClick={() => router.push('/circles')}>{t('calendar.findCircle')}</button>
              : <button className="btn btn--primary" onClick={() => router.push(tab === 'circle' ? `/create?circle=${circleId}` : tab === 'personal' ? '/' : '/create')}>{t(tab === 'personal' ? 'calendar.findPlan' : 'calendar.start')}</button>}
          </section>
        )}
        {[...grouped.entries()].map(([k, list]) => {
          const d = new Date(list[0].time_start);
          return (
            <section key={k} id={`day-${k}`} className="cal__day fade-in">
              <h2 className="cal__date" data-today={k === today || undefined}>
                <b>{fmt(d, { day: 'numeric' })}</b>
                <span>{k === today ? t('when.today') : k === tomorrow ? t('calendar.tomorrow') : fmt(d, { weekday: 'long' })}<small>{fmt(d, { month: 'long' })}</small></span>
              </h2>
              <div className="cal__plans">{list.map((c) => <AgendaRow key={c.id} card={c} why={tab !== 'personal'} />)}</div>
            </section>
          );
        })}
      </main>
    </>
  );
}
