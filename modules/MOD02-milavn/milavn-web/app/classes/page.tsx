'use client';

/* Classes near me (owner, 25 Dec 2026): coaching, camps, workshops and courses, from members and from approved
 * outside trainers. Mine first; then nearby cities and online, each said plainly. */

import Link from 'next/link';
import { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

import ActivityCard from '@/components/ActivityCard';
import ColumnsPicker, { useColumns } from '@/components/ColumnsPicker';
import { CardSkeleton, ErrorState } from '@/components/States';
import TopActions from '@/components/TopActions';
import { api, type Card } from '@/lib/api';
import { SUBJECTS, subjectOf, type Subject } from '@/lib/classes';

type Classes = { place: string; near: Card[]; nearby: Card[]; online: Card[] };

export default function ClassesPage() {
  const { t } = useTranslation();
  const [columns] = useColumns('classes');
  const [data, setData] = useState<Classes | null>(null);
  const [error, setError] = useState(false);
  const [subject, setSubject] = useState<Subject | null>(null);
  const [free, setFree] = useState(false);
  const load = useCallback(() => { setError(false); api<Classes>('/classes').then(setData).catch(() => setError(true)); }, []);
  useEffect(() => { load(); }, [load]);

  const all = data ? [...data.near, ...data.nearby, ...data.online] : [];
  const offered = SUBJECTS.filter((s) => all.some((c) => subjectOf(c) === s));
  const keep = (c: Card) => (!subject || subjectOf(c) === subject) && (!free || (c.price_paise == null && !c.price_note));
  const groups: [string, Card[]][] = data
    ? ([[t('classes.near', { place: data.place }), data.near.filter(keep)], [t('classes.nearby'), data.nearby.filter(keep)], [t('classes.online'), data.online.filter(keep)]] as [string, Card[]][]).filter(([, l]) => l.length > 0)
    : [];

  return (
    <>
      <header className="topbar"><h1>{t('classes.title')}</h1><TopActions search people /></header>
      <main className="screen cls">
        <div className="cls__top">
          <p>{t('classes.lead')}</p>
          <Link href="/classes/new" className="hst__btn cls__offer">{t('classes.offer')}</Link>
        </div>
        {all.length > 0 && (
          <div className="chips chips--scroll" role="group" aria-label={t('classes.filter')}>
            <button type="button" className="chip chip--sm" aria-pressed={subject === null} onClick={() => setSubject(null)}>{t('classes.subject.all')}</button>
            {offered.map((s) => <button key={s} type="button" className="chip chip--sm" aria-pressed={subject === s} onClick={() => setSubject(subject === s ? null : s)}>{t(`classes.subject.${s}`)}</button>)}
            <button type="button" className="chip chip--sm" aria-pressed={free} onClick={() => setFree((v) => !v)}>{t('discover.filters.free')}</button>
          </div>
        )}
        {error && <ErrorState onRetry={load} />}
        {!data && !error && <CardSkeleton count={2} />}
        {groups.map(([name, list], i) => (
          <section key={name} className="cls__group">
            <header className="cls__head"><h2 className="hm-h">{name}</h2>{i === 0 && list.length > 1 && <ColumnsPicker list="classes" />}</header>
            <div className="rail fade-in" data-cols={columns}>{list.map((c) => <ActivityCard key={c.id} card={c} />)}</div>
          </section>
        ))}
        {data && groups.length === 0 && (
          <div className="stack cls__none" role="status">
            <p>{all.length ? t('classes.noneMatch') : t('classes.none', { place: data.place })}</p>
            {all.length > 0 && <button type="button" className="link" onClick={() => { setSubject(null); setFree(false); }}>{t('discover.showEverything')}</button>}
          </div>
        )}
        {data && <p className="cls__outside">{t('classes.academy')} <Link href="/list-event?kind=bootcamp" className="link">{t('classes.listIt')}</Link></p>}
      </main>
    </>
  );
}
