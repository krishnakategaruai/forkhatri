'use client';

/* "List your event" (owner, 2026-12-19; migration 060). Open to anyone, no sign-in: an outside organiser
 * (an expo at HITEX, a festival, a workshop) sends the details, Samaj reviewers check them, and approved
 * events show to members in Home, Discover and on the map. The organiser does not join Milavn; their
 * phone and email are for the reviewers only. */

import Link from 'next/link';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { Glyph } from '@/components/Icons';
import FilePick from '@/components/FilePick';
import PlacePicker, { type PickedPlace } from '@/components/PlacePicker';
import { api, ApiError } from '@/lib/api';

const FORMATS = ['expo', 'festival', 'cultural_night', 'conference', 'workshop', 'talk', 'tournament', 'satsang', 'volunteering', 'meetup', 'bootcamp', 'masterclass'] as const;

export default function ListEventPage() {
  const { t } = useTranslation();
  const [title, setTitle] = useState('');
  // /classes sends trainers here with the kind already chosen.
  const [format, setFormat] = useState<string>(() => (typeof window !== 'undefined' && new URLSearchParams(window.location.search).get('kind') === 'bootcamp' ? 'bootcamp' : 'expo'));
  const [start, setStart] = useState('');
  const [end, setEnd] = useState('');
  const [hours, setHours] = useState('');
  const [venue, setVenue] = useState('');
  const [address, setAddress] = useState('');
  const [place, setPlace] = useState<PickedPlace | null>(null);
  const [free, setFree] = useState(true);
  const [price, setPrice] = useState('');
  const [ticket, setTicket] = useState('');
  const [about, setAbout] = useState('');
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [email, setEmail] = useState('');
  const [poster, setPoster] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [sent, setSent] = useState(false);

  const ticketOk = !ticket.trim() || /^https:\/\/\S+$/i.test(ticket.trim());
  const endOk = !end || (!!start && end > start);
  // A running expo can be listed; one that is already over cannot.
  const [openedAt] = useState(() => Date.now());
  const over = !!start && Date.parse(end || start) < openedAt;
  const phoneOk = /^(\+?91)?[6-9]\d{9}$/.test(phone.replace(/[\s-]/g, ''));
  const ready = title.trim().length >= 3 && !!start && endOk && !over && venue.trim().length >= 2 && !!place && ticketOk && name.trim().length >= 2 && phoneOk;

  const [asked, setAsked] = useState(0);
  const missing = ready ? null : title.trim().length < 3 ? t('listEvent.need.name') : !start ? t('listEvent.need.start') : !endOk ? t('evt.create.endInvalid') : over ? t('listEvent.over')
    : venue.trim().length < 2 ? t('listEvent.need.venue') : !place ? t('listEvent.need.area') : !ticketOk ? t('create.joinLinkInvalid') : name.trim().length < 2 ? t('listEvent.need.you') : t('listEvent.phoneInvalid');
  const send = async () => {
    if (!ready || !place) return;
    setBusy(true); setErr(null);
    const f = new FormData();
    const put = (k: string, v: string | number | boolean | null | undefined) => { if (v !== null && v !== undefined && v !== '') f.append(k, String(v)); };
    put('title', title.trim()); put('event_format', format);
    put('time_start', new Date(start).toISOString()); put('time_end', end ? new Date(end).toISOString() : null);
    put('daily_hours', hours.trim()); put('venue_name', venue.trim()); put('venue_address', address.trim());
    put('locality_city', place.locality_city); put('locality_zone', place.locality_zone); put('locality_locality', place.locality_locality);
    put('locality_state', place.locality_state); put('locality_lat', place.lat); put('locality_lng', place.lon);
    put('is_free', free); put('price_note', free ? null : price.trim()); put('ticket_url', ticket.trim());
    put('description', about.trim()); put('organiser_name', name.trim()); put('organiser_phone', phone.replace(/[\s-]/g, '')); put('organiser_email', email.trim());
    if (poster) f.append('poster', poster);
    try {
      await api('/public/listings', { form: f, idempotent: true });
      setSent(true);
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : t('state.error'));
    } finally { setBusy(false); }
  };

  if (sent) {
    return (
      <main className="screen le">
        <div className="le-done fade-in">
          <span className="le-done__emo" aria-hidden="true"><Glyph e="🎪" /></span>
          <h1 className="h1">{t('listEvent.sentTitle')}</h1>
          {/* What happens next, shown as three steps lighting up one after another. */}
          <ol className="le-steps" aria-label={t('listEvent.stepsLabel')}>
            <li className="le-step le-step--1"><span aria-hidden="true"><Glyph e="📨" /></span>{t('listEvent.step1')}</li>
            <li className="le-step le-step--2"><span aria-hidden="true"><Glyph e="🔎" /></span>{t('listEvent.step2')}</li>
            <li className="le-step le-step--3"><span aria-hidden="true"><Glyph e="👥" /></span>{t('listEvent.step3')}</li>
          </ol>
          <p className="caption">{t('listEvent.sentBody')}</p>
          <button type="button" className="btn btn--secondary" onClick={() => { setSent(false); setTitle(''); setPoster(null); }}>{t('listEvent.another')}</button>
        </div>
      </main>
    );
  }

  return (
    <main className="screen le">
      <header className="le-head">
        <span className="le-head__emo" aria-hidden="true"><Glyph e="🎪" /></span>
        <h1 className="h1">{t('listEvent.title')}</h1>
        <p className="caption">{t('listEvent.lead')}</p>
      </header>

      <label className="field">
        <span className="field__label">{t('listEvent.name')}</span>
        <input className="field__input" maxLength={120} value={title} onChange={(e) => setTitle(e.target.value)} placeholder={t('listEvent.namePh')} />
      </label>
      <label className="field">
        <span className="field__label">{t('listEvent.kind')}</span>
        <select className="field__input" value={format} onChange={(e) => setFormat(e.target.value)}>
          {FORMATS.map((k) => <option key={k} value={k}>{t(`evt.format.${k}`)}</option>)}
        </select>
      </label>
      <div className="le-two">
        <label className="field">
          <span className="field__label">{t('listEvent.starts')}</span>
          <input className="field__input" type="datetime-local" value={start} onChange={(e) => setStart(e.target.value)} />
        </label>
        <label className="field">
          <span className="field__label">{t('listEvent.ends')}</span>
          <input className="field__input" type="datetime-local" value={end} min={start || undefined} onChange={(e) => setEnd(e.target.value)} aria-invalid={!endOk} />
        </label>
      </div>
      {!endOk && <span className="field__error" role="alert">{t('evt.create.endInvalid')}</span>}
      {endOk && over && <span className="field__error" role="alert">{t('listEvent.over')}</span>}
      <label className="field">
        <span className="field__label">{t('listEvent.hours')}</span>
        <input className="field__input" maxLength={80} value={hours} onChange={(e) => setHours(e.target.value)} placeholder={t('listEvent.hoursPh')} />
      </label>

      <label className="field">
        <span className="field__label">{t('listEvent.venue')}</span>
        <input className="field__input" maxLength={160} value={venue} onChange={(e) => setVenue(e.target.value)} placeholder={t('listEvent.venuePh')} />
      </label>
      <PlacePicker city={place?.locality_city ?? ''} locality={place?.locality_locality ?? ''} state={place?.locality_state} onChange={setPlace} label={t('listEvent.area')} searchPath="/public/listings/places" />
      <label className="field">
        <span className="field__label">{t('listEvent.address')}</span>
        <textarea className="field__input" rows={2} maxLength={400} value={address} onChange={(e) => setAddress(e.target.value)} />
      </label>

      <div className="field">
        <span className="field__label">{t('listEvent.entry')}</span>
        <div className="chips" role="radiogroup" aria-label={t('listEvent.entry')}>
          <button type="button" className="chip" role="radio" aria-checked={free} aria-pressed={free} onClick={() => setFree(true)}>{t('listEvent.free')}</button>
          <button type="button" className="chip" role="radio" aria-checked={!free} aria-pressed={!free} onClick={() => setFree(false)}>{t('listEvent.paid')}</button>
        </div>
      </div>
      {!free && (
        <label className="field fade-in">
          <span className="field__label">{t('listEvent.price')}</span>
          <input className="field__input" maxLength={80} value={price} onChange={(e) => setPrice(e.target.value)} placeholder={t('listEvent.pricePh')} />
        </label>
      )}
      <label className="field">
        <span className="field__label">{t('listEvent.ticket')}</span>
        <input className="field__input" type="url" inputMode="url" maxLength={500} value={ticket} onChange={(e) => setTicket(e.target.value)} placeholder="https://" aria-invalid={!ticketOk} />
        {!ticketOk && <span className="field__error" role="alert">{t('create.joinLinkInvalid')}</span>}
      </label>
      <label className="field">
        <span className="field__label">{t('listEvent.about')}</span>
        <textarea className="field__input" rows={4} maxLength={2000} value={about} onChange={(e) => setAbout(e.target.value)} placeholder={t('listEvent.aboutPh')} />
      </label>
      <div className="field">
        <span className="field__label">{t('listEvent.poster')}</span>
        <FilePick label={t('create.coverPick')} chosen={poster?.name} accept="image/jpeg,image/png,image/webp" onPick={setPoster} />
      </div>

      <h2 className="h2 le-sub">{t('listEvent.you')}</h2>
      <p className="caption" style={{ margin: 0 }}>{t('listEvent.youNote')}</p>
      <label className="field">
        <span className="field__label">{t('listEvent.organiser')}</span>
        <input className="field__input" maxLength={120} value={name} onChange={(e) => setName(e.target.value)} />
      </label>
      <div className="le-two">
        <label className="field">
          <span className="field__label">{t('listEvent.phone')}</span>
          <input className="field__input" type="tel" inputMode="tel" maxLength={16} value={phone} onChange={(e) => setPhone(e.target.value)} aria-invalid={!!phone && !phoneOk} />
        </label>
        <label className="field">
          <span className="field__label">{t('listEvent.email')}</span>
          <input className="field__input" type="email" inputMode="email" maxLength={254} value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
      </div>
      {!!phone && !phoneOk && <span className="field__error" role="alert">{t('listEvent.phoneInvalid')}</span>}

      {asked > 0 && missing && <p key={asked} className="mk-missing" role="alert"><span aria-hidden="true"><Glyph e="👉" /></span>{missing}</p>}
      {err && <p className="field__error" role="alert">{err}</p>}
      <button type="button" className="btn btn--primary btn--block" disabled={busy} onClick={() => (missing ? setAsked((n) => n + 1) : void send())}>{busy ? t('listEvent.sending') : t('listEvent.send')}</button>
      <p className="caption le-foot">{t('listEvent.reviewNote')} <Link href="/" className="link">{t('app.name')}</Link></p>
    </main>
  );
}
