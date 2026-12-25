'use client';

/* Offer a class: what, which days, what time (one batch or a few), where, how many and how much. */

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import FilePick from '@/components/FilePick';
import PlacePicker, { type PickedPlace } from '@/components/PlacePicker';
import { api, ApiError } from '@/lib/api';
import { weekdayName } from '@/lib/classes';
import { useIdentity } from '@/lib/identity';

const SUBJECT_CATEGORY = [['sports', 'play'], ['arts', 'celebrate'], ['food', 'eat'], ['health', 'learn'], ['study', 'learn'], ['other', 'meet']] as const;
const day = (offset: number) => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Kolkata' }).format(new Date(Date.now() + offset * 86_400_000));

export default function NewClassPage() {
  const { t, i18n } = useTranslation();
  const router = useRouter();
  const { profile } = useIdentity();
  const [title, setTitle] = useState('');
  const [subject, setSubject] = useState<string | null>(null);
  const [first, setFirst] = useState(() => day(7));
  const [weekdays, setWeekdays] = useState<number[]>([]);
  const [weeks, setWeeks] = useState(4);
  const [batches, setBatches] = useState([{ start: '18:00', end: '19:00' }]);
  const [picked, setPicked] = useState<PickedPlace | null>(null);
  const [address, setAddress] = useState('');
  const [seats, setSeats] = useState('');
  const [price, setPrice] = useState('');
  const [about, setAbout] = useState('');
  const [cover, setCover] = useState<{ media_id: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [asked, setAsked] = useState(0);
  // The member's own area until they choose another.
  const place: PickedPlace | null = picked ?? (profile ? { locality_city: profile.locality_city, locality_zone: profile.locality_zone, locality_locality: profile.locality_locality, locality_state: profile.locality_state ?? null, lat: profile.locality_lat ?? null, lon: profile.locality_lng ?? null } : null);

  const count = (() => {
    if (!weekdays.length) return 1;
    const from = Date.parse(`${first}T12:00:00Z`);
    return Array.from({ length: weeks * 7 }, (_, i) => (new Date(from + i * 86_400_000).getUTCDay() + 6) % 7).filter((d) => weekdays.includes(d)).length;
  })();
  const timesOk = batches.every((b) => b.start && b.end && b.end > b.start) && new Set(batches.map((b) => b.start)).size === batches.length;
  const rupees = price.trim() ? Number(price) : 0;
  const priceOk = !price.trim() || (Number.isFinite(rupees) && rupees >= 1 && rupees <= 100000);
  const seatsOk = !seats.trim() || (Number.isInteger(Number(seats)) && Number(seats) >= 1);
  const missing = title.trim().length < 3 ? t('classes.need.name') : !subject ? t('classes.need.subject') : !first || first < day(0) ? t('classes.need.date') : count > 80 ? t('classes.need.fewer')
    : !timesOk ? t('classes.need.time') : !place?.locality_city ? t('create.need.where') : !seatsOk ? t('classes.need.seats') : !priceOk ? t('create.need.price') : null;

  const upload = async (file: File) => {
    const form = new FormData(); form.append('photo', file);
    try { setCover(await api<{ media_id: string }>('/occurrences/cover', { form })); }
    catch (e) { setErr(e instanceof ApiError ? e.message : t('state.error')); }
  };

  const send = async () => {
    if (missing || !place) { setAsked((n) => n + 1); return; }
    setBusy(true); setErr(null);
    try {
      const r = await api<{ batches: { slug: string }[] }>('/classes', { idempotent: true, body: {
        title: title.trim(), intent_category: SUBJECT_CATEGORY.find(([s]) => s === subject)![1], first_date: first, weekdays, weeks, batches,
        locality_city: place.locality_city, locality_zone: place.locality_zone, locality_locality: place.locality_locality, locality_state: place.locality_state,
        locality_lat: place.lat, locality_lng: place.lon, venue_address: address.trim() || null, description: about.trim() || null,
        capacity: seats.trim() ? Number(seats) : null, price_paise: price.trim() ? Math.round(rupees * 100) : null, cover_image_media_id: cover?.media_id ?? null,
      } });
      router.replace(`/a/${r.batches[0].slug}`);
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : t('state.error'));
      setBusy(false);
    }
  };

  const setBatch = (i: number, k: 'start' | 'end', v: string) => setBatches((all) => all.map((b, j) => (j === i ? { ...b, [k]: v } : b)));

  return (
    <>
      <header className="topbar">
        <button className="icon-btn" aria-label={t('common.back')} onClick={() => router.back()}>
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true"><path d="M15 6l-6 6 6 6" /></svg>
        </button>
        <h1 style={{ fontSize: 'var(--t-lg)' }}>{t('classes.offer')}</h1>
        <span style={{ width: 44 }} />
      </header>
      <main className="screen cls-new">
        <label className="field">
          <span className="field__label">{t('classes.name')}</span>
          <input className="field__input" maxLength={140} value={title} onChange={(e) => setTitle(e.target.value)} placeholder={t('classes.namePh')} />
        </label>
        <div className="field">
          <span className="field__label">{t('classes.about')}</span>
          <div className="chips" role="radiogroup" aria-label={t('classes.about')}>
            {SUBJECT_CATEGORY.map(([s]) => <button key={s} type="button" role="radio" className="chip chip--sm" aria-checked={subject === s} aria-pressed={subject === s} onClick={() => setSubject(s)}>{t(`classes.subject.${s}`)}</button>)}
          </div>
        </div>

        <label className="field">
          <span className="field__label">{t('classes.first')}</span>
          <input className="field__input" type="date" min={day(0)} value={first} onChange={(e) => setFirst(e.target.value)} />
        </label>
        <div className="field">
          <span className="field__label">{t('classes.days')}</span>
          <div className="cls-days" role="group" aria-label={t('classes.days')}>
            {[0, 1, 2, 3, 4, 5, 6].map((d) => <button key={d} type="button" className="chip" aria-pressed={weekdays.includes(d)} onClick={() => setWeekdays((w) => (w.includes(d) ? w.filter((x) => x !== d) : [...w, d]))}>{weekdayName(d, i18n.language)}</button>)}
          </div>
          <span className="caption">{t('classes.daysHint')}</span>
        </div>
        {weekdays.length > 0 && (
          <div className="row row--between fade-in">
            <span className="field__label">{t('classes.weeks')}</span>
            <div className="stepper" aria-live="polite">
              <button type="button" aria-label={t('classes.fewerWeeks')} onClick={() => setWeeks((n) => Math.max(1, n - 1))}>−</button>
              <output>{weeks}</output>
              <button type="button" aria-label={t('classes.moreWeeks')} onClick={() => setWeeks((n) => Math.min(12, n + 1))}>+</button>
            </div>
          </div>
        )}

        <div className="field">
          <span className="field__label">{t('classes.time')}</span>
          {batches.map((b, i) => (
            <div key={i} className="cls-batch">
              <input className="field__input" type="time" aria-label={t('evt.agenda.from')} value={b.start} onChange={(e) => setBatch(i, 'start', e.target.value)} />
              <span>{t('classes.to')}</span>
              <input className="field__input" type="time" aria-label={t('evt.create.endsAt')} value={b.end} onChange={(e) => setBatch(i, 'end', e.target.value)} />
              {batches.length > 1 && <button type="button" className="icon-btn" aria-label={t('evt.manage.remove')} onClick={() => setBatches((all) => all.filter((_, j) => j !== i))}>×</button>}
            </div>
          ))}
          {batches.length < 4 && <button type="button" className="link cls-add" onClick={() => setBatches((all) => [...all, { start: '07:00', end: '08:00' }])}>{t('classes.addBatch')}</button>}
          <span className="caption">{t('classes.summary', { count })}</span>
        </div>

        <div className="stack" style={{ gap: 8 }}>
          <span className="field__label">{t('create.where')}</span>
          <PlacePicker city={place?.locality_city ?? ''} locality={place?.locality_locality ?? ''} state={place?.locality_state} onChange={setPicked} label={t('create.where')} />
          <label className="field">
            <span className="field__label">{t('create.venueAddress')}</span>
            <textarea className="field__input" rows={2} maxLength={400} value={address} onChange={(e) => setAddress(e.target.value)} placeholder={t('create.venueAddressHint')} />
          </label>
        </div>

        <div className="cls-two">
          <label className="field">
            <span className="field__label">{t(batches.length > 1 ? 'classes.seatsEach' : 'classes.seats')}</span>
            <input className="field__input" type="number" inputMode="numeric" min={1} value={seats} onChange={(e) => setSeats(e.target.value)} placeholder={t('create.noLimit')} />
          </label>
          <label className="field">
            <span className="field__label">{t('classes.price')}</span>
            <input className="field__input" type="number" inputMode="decimal" min={1} max={100000} value={price} onChange={(e) => setPrice(e.target.value)} placeholder={t('pay.free')} />
          </label>
        </div>
        {price.trim() !== '' && <p className="caption fade-in" style={{ margin: 0 }}>{t('classes.priceNote')}</p>}
        <label className="field">
          <span className="field__label">{t('create.description')}</span>
          <textarea className="field__input" rows={3} maxLength={2000} value={about} onChange={(e) => setAbout(e.target.value)} placeholder={t('classes.descPh')} />
        </label>
        <div className="field">
          <span className="field__label">{t('create.cover')}</span>
          <FilePick label={t('create.coverPick')} chosen={cover ? t('create.coverChange') : null} accept="image/*" onPick={(f) => { if (f) void upload(f); }} />
        </div>

        <p className="caption" style={{ margin: 0 }}>{t('classes.introLater')}</p>
        {asked > 0 && missing && <p key={asked} className="mk-missing" role="alert">{missing}</p>}
        {err && <p className="field__error" role="alert">{err}</p>}
        <button type="button" className="btn btn--primary btn--block" disabled={busy} onClick={() => void send()}>{busy ? t('state.loading') : t('classes.publish')}</button>
        <p className="caption" style={{ textAlign: 'center' }}>{t('classes.academy')} <Link href="/list-event?kind=bootcamp" className="link">{t('classes.listIt')}</Link></p>
      </main>
    </>
  );
}
