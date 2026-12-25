'use client';

/* Profile (FR002, FR003, FR041, FR085, FR087, FR088 · UX17 · UI17): the page
 * is about the person — identity, how the community sees them, interests,
 * what they host and go to. Preferences (language, appearance, location
 * precision, help, sign-out, delete) live behind one gear icon in a sheet,
 * so settings never crowd the profile. Deletion itself is a ForKhatri
 * platform action. */

import { Bell, Camera, Globe, Glyph, HelpCircle, LayoutGrid, LogOut, MapPin, Settings, SunMoon, Trash2, Wallet } from '@/components/Icons';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

import AgendaRow from '@/components/AgendaRow';
import InterestPicker from '@/components/InterestPicker';
import { Modal, Sheet } from '@/components/Sheet';
import { Toast } from '@/components/States';
import PlacePicker from '@/components/PlacePicker';
import TopActions from '@/components/TopActions';
import { api, ApiError, resolveMediaUrl, type Card, type Profile } from '@/lib/api';
import { LANGUAGE_NATIVE, SUPPORTED_LANGUAGES, type Language } from '@/lib/i18n/config';
import { chooseLanguage } from '@/lib/i18n/provider';
import { formatDateLong, formatInr } from '@/lib/format';
import { interestLabel } from '@/lib/interests';
import { useIdentity } from '@/lib/identity';
import { FORKHATRI_ACCOUNT_URL, FORKHATRI_ENTRANCE_URL } from '@/lib/platform';
import { readThemeChoice, setThemeChoice, type ThemeChoice } from '@/lib/theme';

type MyTicket = { id: string; status: string; amount_paise: number; refund_amount_paise: number | null; title: string; slug: string; time_start: string };

const isOver = (c: Card) => new Date(c.time_end ?? new Date(c.time_start).getTime() + 7200000).getTime() < Date.now();

export default function MePage() {
  const { t } = useTranslation();
  const router = useRouter();
  const { identity, profile, setProfile, signOut } = useIdentity();
  const [edit, setEdit] = useState(false);
  const [settings, setSettings] = useState(false);
  const [bio, setBio] = useState(profile?.bio ?? '');
  // [FR003, 2026-10-06] Interests are optional and fully editable here: add, remove, or add your own words.
  const [picks, setPicks] = useState<string[]>(profile?.interests ?? []);
  const [photo, setPhoto] = useState<File | null>(null);
  const [precision, setPrecision] = useState<string>('locality');
  const [noPhotos, setNoPhotos] = useState(false); // FR113
  const [theme, setTheme] = useState<ThemeChoice>('system');
  const [reputation, setReputation] = useState<string[]>([]);
  const [mine, setMine] = useState<{ participating: Card[]; hosting: Card[] } | null>(null);
  const [help, setHelp] = useState(false);
  const [supportText, setSupportText] = useState('');
  const [del, setDel] = useState(false);
  const [wipe, setWipe] = useState(false); // 056: delete my data in Milavn
  const [wipeWord, setWipeWord] = useState('');
  const [wiping, setWiping] = useState(false);
  const [paySheet, setPaySheet] = useState(false);
  const [tickets, setTickets] = useState<MyTicket[] | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const openPayments = async () => { setPaySheet(true); try { setTickets(await api<MyTicket[]>('/tickets/mine')); } catch { setTickets([]); } };
  const say = (m: string) => { setToast(m); setTimeout(() => setToast(null), 2000); };

  useEffect(() => {
    api<{ precision_level: string }>('/privacy/location').then((r) => setPrecision(r.precision_level)).catch(() => undefined);
    api<{ prefer_not_pictured: boolean }>('/moments/preference').then((r) => setNoPhotos(r.prefer_not_pictured)).catch(() => undefined);
    api<{ participating: Card[]; hosting: Card[] }>('/occurrences/mine').then(setMine).catch(() => undefined);
    setTheme(readThemeChoice());
  }, [identity]);
  useEffect(() => { setBio(profile?.bio ?? ''); setPicks(profile?.interests ?? []); }, [profile]);
  useEffect(() => {
    if (!identity) return;
    api<string[]>(`/people/reputation/${identity.member_id}`).then(setReputation).catch(() => setReputation([]));
  }, [identity]);

  const chooseTheme = (v: ThemeChoice) => { setTheme(v); setThemeChoice(v); };

  const saveEdit = async () => {
    const form = new FormData();
    form.append('bio', bio);
    if (photo) form.append('photo', photo);
    try {
      let p = await api<Profile>('/profile/enrichment', { method: 'PATCH', form });
      const changed = picks.length !== p.interests.length || picks.some((x) => !p.interests.includes(x));
      if (changed) p = await api<Profile>('/profile/interests', { method: 'PUT', body: { interests: picks } });
      setProfile(p); setEdit(false); setPhoto(null); say(t('profile.saved'));
    }
    catch (e) { say(e instanceof ApiError ? e.message : t('state.error')); }
  };
  const removeInterest = async (tag: string) => {
    if (!profile) return;
    try { setProfile(await api<Profile>('/profile/interests', { method: 'PUT', body: { interests: profile.interests.filter((x) => x !== tag) } })); say(t('profile.saved')); }
    catch (e) { say(e instanceof ApiError ? e.message : t('state.error')); }
  };
  const setLang = async (l: Language) => {
    chooseLanguage(l);
    try { setProfile(await api<Profile>('/profile/language', { method: 'PATCH', body: { language_preference: l } })); } catch { /* local applies anyway */ }
  };
  const setPrec = async (lvl: string) => {
    try { const r = await api<{ precision_level: string }>('/privacy/location', { method: 'PUT', body: { precision_level: lvl } }); setPrecision(r.precision_level); say(t('profile.saved')); }
    catch (e) { say(e instanceof ApiError ? e.message : t('state.error')); }
  };
  const wipeMyData = async () => {
    setWiping(true);
    try {
      await api('/privacy/delete-account-data', { method: 'POST', body: { confirm: 'DELETE' } });
      say(t('profile.deleteDataDone'));
      setTimeout(() => window.location.assign(`${FORKHATRI_ENTRANCE_URL}/`), 1200);
    } catch (e) { setWiping(false); say(e instanceof ApiError ? e.message : t('state.error')); }
  };
  const sendSupport = async () => {
    if (!identity) return;
    try { await api('/safety/reports', { body: { subject_type: 'content', subject_id: identity.member_id, reason_category: 'other', description: `[support] ${supportText}` }, idempotent: true }); setHelp(false); setSupportText(''); say(t('safety.submitted')); }
    catch (e) { say(e instanceof ApiError ? e.message : t('state.error')); }
  };

  if (!identity || !profile) return <main className="screen" />;
  const lang = (profile.language_preference as Language) ?? 'en';
  const place = profile.locality_locality ?? profile.locality_city;
  // What is ahead first, soonest on top; what has been is its own quieter list.
  const ahead = (l: Card[]) => l.filter((c) => !isOver(c)).sort((a, b) => a.time_start.localeCompare(b.time_start));
  const been = [...new Map([...(mine?.participating ?? []), ...(mine?.hosting ?? [])].filter(isOver).map((c) => [c.id, c])).values()].sort((a, b) => b.time_start.localeCompare(a.time_start));

  return (
    <>
      <header className="topbar">
        <h1>{t('profile.title')}</h1>
        <div className="row" style={{ gap: 8 }}>
          <button className="icon-btn" aria-label={t('profile.settings')} onClick={() => setSettings(true)}><Settings size={20} strokeWidth={1.8} aria-hidden="true" /></button>
          <TopActions />
        </div>
      </header>
      <main className="screen" style={{ gap: 40 }}>
        <div className="person__head fade-in">
          {profile.photo_url || identity.avatar ? <img className="avatar avatar--xl" src={resolveMediaUrl(profile.photo_url ?? identity.avatar) ?? ''} alt="" /> : <span className="avatar avatar--xl" />}
          <div className="grow">
            <div className="greeting" style={{ fontSize: 'var(--t-xl)' }}>{identity.display_name}</div>
            <div className="caption">@{identity.handle} · <MapPin size={12} aria-hidden="true" style={{ verticalAlign: '-1px' }} /> {[place, profile.locality_locality ? profile.locality_city : null, profile.locality_state].filter((v, i, a) => v && a.indexOf(v) === i).join(', ')}</div>
            {profile.bio && <p className="muted" style={{ margin: '4px 0 0' }}>{profile.bio}</p>}
          </div>
          <button className="btn btn--secondary btn--sm" onClick={() => setEdit(true)}>{t('profile.edit')}</button>
        </div>

        <div className="stack" style={{ gap: 6 }}>
          <span className="label">{t('profile.homePlace')}</span>
          <PlacePicker
            city={profile.locality_city} locality={profile.locality_locality ?? ''} state={profile.locality_state} label={t('profile.homePlace')}
            onChange={async (p) => {
              try {
                setProfile(await api<Profile>('/profile/place', { method: 'PATCH', body: { locality_city: p.locality_city, locality_zone: p.locality_zone, locality_locality: p.locality_locality, locality_state: p.locality_state, locality_lat: p.lat, locality_lng: p.lon } }));
                say(t('profile.saved'));
              } catch (e) { say(e instanceof ApiError ? e.message : t('state.error')); }
            }}
          />
        </div>

        <div className="row" style={{ gap: 8 }}>
          <div className="stat"><b>{ahead(mine?.hosting ?? []).length}</b><span>{t('profile.hosting')}</span></div>
          <div className="stat"><b>{ahead(mine?.participating ?? []).length}</b><span>{t('profile.attending')}</span></div>
          <Link href="/people" className="stat" style={{ textDecoration: 'none' }}><b>→</b><span>{t('people.title')}</span></Link>
        </div>

        {reputation.length > 0 && (
          <section className="stack" style={{ gap: 8 }}>
            <span className="label">{t('profile.reputation')}</span>
            <div className="chips">{reputation.map((r) => <span key={r} className="pill pill--trust">{r}</span>)}</div>
          </section>
        )}

        <section className="stack" style={{ gap: 8 }}>
          <span className="label">{t('profile.interests')}</span>
          <div className="chips">
            {profile.interests.map((tag, i) => (
              <button key={tag} type="button" className="chip chip--sm chip--on" onClick={() => removeInterest(tag)} aria-label={t('interest.remove', { name: interestLabel(t, tag, profile.interest_labels[i]) })}>
                {interestLabel(t, tag, profile.interest_labels[i])} <span aria-hidden="true">✕</span>
              </button>
            ))}
            <button type="button" className="chip chip--sm" onClick={() => setEdit(true)}>＋ {t('interest.add')}</button>
          </div>
          {profile.interests.length === 0 && <span className="caption">{t('interest.noneYet')}</span>}
        </section>

        {mine && mine.participating.length > 0 && (
          <section className="stack" style={{ gap: 12 }}>
            <div className="section__head"><h2>{t('profile.attending')}</h2><Link href="/calendar" className="link caption">{t('nav.calendar')} ›</Link></div>
            {ahead(mine.participating).length > 0
              ? <div className="person__plans">{ahead(mine.participating).slice(0, 6).map((c) => <AgendaRow key={c.id} card={c} showDay />)}</div>
              : <p className="caption" style={{ margin: 0 }}>{t('calendar.empty')}</p>}
          </section>
        )}
        {mine && mine.hosting.length > 0 && (
          <section className="stack" style={{ gap: 12 }}>
            <div className="section__head"><h2>{t('profile.hosting')}</h2><span className="count-chip">{ahead(mine.hosting).length}</span></div>
            {ahead(mine.hosting).length > 0
              ? <div className="person__plans">{ahead(mine.hosting).slice(0, 6).map((c) => <AgendaRow key={c.id} card={c} showDay />)}</div>
              : <p className="caption" style={{ margin: 0 }}>{t('person.noHosting')}</p>}
          </section>
        )}
        {mine && been.length > 0 && (
          <section className="stack" style={{ gap: 12 }}>
            <div className="section__head"><h2>{t('profile.been')}</h2></div>
            <div className="person__plans">{been.slice(0, 6).map((c) => <AgendaRow key={c.id} card={c} showDay past />)}</div>
          </section>
        )}
      </main>

      <Sheet open={settings} onClose={() => setSettings(false)} label={t('profile.settings')}>
        <div className="stack" style={{ gap: 16 }}>
          <h2 className="h2">{t('profile.settings')}</h2>
          <div className="setrow"><span className="setrow__icon"><Globe size={18} aria-hidden="true" /></span><span className="grow">{t('profile.language')}</span>
            <div className="chips">{SUPPORTED_LANGUAGES.map((l) => <button key={l} className="chip chip--sm" aria-pressed={lang === l} onClick={() => setLang(l)}>{LANGUAGE_NATIVE[l]}</button>)}</div></div>
          <div className="setrow"><span className="setrow__icon"><SunMoon size={18} aria-hidden="true" /></span><span className="grow">{t('profile.appearance')}</span>
            <div className="chips">{(['system', 'light', 'dark'] as const).map((v) => <button key={v} className="chip chip--sm" aria-pressed={theme === v} onClick={() => chooseTheme(v)}>{t(`profile.${v}`)}</button>)}</div></div>
          <div className="setrow"><span className="setrow__icon"><MapPin size={18} aria-hidden="true" /></span><span className="grow">{t('profile.locationPrivacy')}<br /><span className="caption">{t('profile.locationBody')}</span></span>
            <div className="chips">{['city', 'zone', 'locality'].map((v) => <button key={v} className="chip chip--sm" aria-pressed={precision === v} onClick={() => setPrec(v)}>{t(`profile.precision.${v}`)}</button>)}</div></div>
          <div className="setrow"><span className="setrow__icon"><Camera size={18} aria-hidden="true" /></span><span className="grow">{t('moments.prefTitle')}<br /><span className="caption">{t('moments.prefBody')}</span></span>
            <div className="chips">
              {[false, true].map((v) => <button key={String(v)} className="chip chip--sm" aria-pressed={noPhotos === v} onClick={async () => { try { const r = await api<{ prefer_not_pictured: boolean }>('/moments/preference', { method: 'PUT', body: { prefer_not_pictured: v } }); setNoPhotos(r.prefer_not_pictured); say(t('profile.saved')); } catch (e) { say(e instanceof ApiError ? e.message : t('state.error')); } }}>{v ? t('moments.prefNo') : t('moments.prefFine')}</button>)}
            </div></div>
          <button className="setrow setrow--tap" onClick={() => { setSettings(false); void openPayments(); }}><span className="setrow__icon"><Wallet size={18} aria-hidden="true" /></span><span className="grow">{t('pay.mine.title')}</span><span className="muted">›</span></button>
          <Link href="/notifications" className="setrow setrow--tap" onClick={() => setSettings(false)}><span className="setrow__icon"><Bell size={18} aria-hidden="true" /></span><span className="grow">{t('notifications.settings')}</span><span className="muted">›</span></Link>
          {identity.scopes.includes('milavn.moderate') && <Link href="/admin/moderation" className="setrow setrow--tap"><span className="setrow__icon"><Glyph e="🛡" /></span><span className="grow">{t('moderation.title')}</span><span className="muted">›</span></Link>}
          <a href={`${FORKHATRI_ENTRANCE_URL}/`} className="setrow setrow--tap"><span className="setrow__icon"><LayoutGrid size={18} aria-hidden="true" /></span><span className="grow">{t('platform.backToHub')}</span><span className="muted">›</span></a>
          <button className="setrow setrow--tap" onClick={() => { setSettings(false); setHelp(true); }}><span className="setrow__icon"><HelpCircle size={18} aria-hidden="true" /></span><span className="grow">{t('profile.help')}</span><span className="muted">›</span></button>
          <button className="setrow setrow--tap" onClick={() => { void signOut(); }}><span className="setrow__icon"><LogOut size={18} aria-hidden="true" /></span><span className="grow">{t('profile.signOut')}</span></button>
          <button className="setrow setrow--tap" style={{ color: 'var(--danger)' }} onClick={() => { setSettings(false); setWipeWord(''); setWipe(true); }}><span className="setrow__icon"><Trash2 size={18} aria-hidden="true" /></span><span className="grow">{t('profile.deleteData')}</span></button>
          <button className="setrow setrow--tap" style={{ color: 'var(--danger)' }} onClick={() => { setSettings(false); setDel(true); }}><span className="setrow__icon"><Trash2 size={18} aria-hidden="true" /></span><span className="grow">{t('profile.deleteAccount')}</span></button>
        </div>
      </Sheet>

      <Sheet open={paySheet} onClose={() => setPaySheet(false)} label={t('pay.mine.title')}>
        <div className="stack" style={{ gap: 12 }}>
          <h2 className="h2">{t('pay.mine.title')}</h2>
          {tickets === null && <div className="sk" style={{ height: 64 }} />}
          {tickets && tickets.length === 0 && <p className="caption" style={{ margin: 0 }}>{t('pay.mine.empty')}</p>}
          {tickets && tickets.length > 0 && (
            <div className="list">
              {tickets.map((p) => (
                <Link key={p.id} href={`/a/${p.slug}`} className="lrow lrow--tap" onClick={() => setPaySheet(false)}>
                  <span className="grow" style={{ minWidth: 0 }}><b className="truncate" style={{ display: 'block' }}>{p.title}</b><span className="caption">{formatDateLong(p.time_start, lang)}</span></span>
                  <span className="stack" style={{ gap: 2, alignItems: 'flex-end' }}>
                    <b>{formatInr(p.status === 'refunded' || p.status === 'refund_pending' ? (p.refund_amount_paise ?? p.amount_paise) : p.amount_paise, lang)}</b>
                    <span className="caption">{t(`pay.mine.status.${p.status}`)}</span>
                  </span>
                </Link>
              ))}
            </div>
          )}
          <p className="caption" style={{ margin: 0 }}>{t('pay.mine.note')}</p>
        </div>
      </Sheet>

      <Sheet open={edit} onClose={() => setEdit(false)} label={t('profile.edit')}>
        <div className="stack">
          <h2 className="h2">{t('profile.edit')}</h2>
          <div className="field">
            <span className="field__label">{t('profile.photo')}</span>
            {/* Real buttons in the member's language, not the browser's English "Choose File". */}
            <div className="row" style={{ gap: 8, flexWrap: 'wrap' }}>
              <label className="btn btn--secondary btn--sm" style={{ cursor: 'pointer' }}>
                {t('interest.takePhoto')}
                <input type="file" accept="image/*" capture="user" hidden onChange={(e) => setPhoto(e.target.files?.[0] ?? null)} />
              </label>
              <label className="btn btn--ghost btn--sm" style={{ cursor: 'pointer' }}>
                {t('interest.fromGallery')}
                <input type="file" accept="image/*" hidden onChange={(e) => setPhoto(e.target.files?.[0] ?? null)} />
              </label>
            </div>
            {photo && <span className="caption">{t('interest.photoChosen', { name: photo.name })}</span>}
          </div>
          <label className="field"><span className="field__label">{t('profile.bio')}</span><textarea placeholder={t('profile.bioPlaceholder')} value={bio} onChange={(e) => setBio(e.target.value)} maxLength={280} /></label>
          <div className="stack" style={{ gap: 8 }}>
            <span className="field__label">{t('profile.interests')}</span>
            <InterestPicker value={picks} onChange={setPicks} />
          </div>
          <button className="btn btn--primary btn--block" onClick={saveEdit}>{t('create.save')}</button>
        </div>
      </Sheet>

      <Sheet open={help} onClose={() => setHelp(false)} label={t('help.title')}>
        <div className="stack">
          <h2 className="h2">{t('help.title')}</h2>
          {[1, 2, 3].map((n) => <details key={n} className="card" style={{ padding: 12 }}><summary style={{ fontWeight: 600, cursor: 'pointer' }}>{t(`help.faq${n}q`)}</summary><p className="muted" style={{ margin: '8px 0 0' }}>{t(`help.faq${n}a`)}</p></details>)}
          <span className="label">{t('help.contact')}</span>
          <span className="caption">{t('help.contactBody')}</span>
          <label className="field"><textarea value={supportText} onChange={(e) => setSupportText(e.target.value)} /></label>
          <button className="btn btn--primary btn--block" disabled={!supportText.trim()} onClick={sendSupport}>{t('help.send')}</button>
        </div>
      </Sheet>

      <Modal open={del} onClose={() => setDel(false)} label={t('profile.deleteAccount')}>
        <div className="stack">
          <h2 className="h2">{t('profile.deleteAccount')}</h2>
          <p className="muted" style={{ margin: 0 }}>{t('profile.deleteBody')}</p>
          <div className="row"><button className="btn btn--ghost grow" onClick={() => setDel(false)}>{t('common.cancel')}</button><button className="btn btn--danger grow" onClick={() => { setDel(false); window.location.assign(FORKHATRI_ACCOUNT_URL); }}>{t('profile.deleteConfirm')}</button></div>
        </div>
      </Modal>
      <Modal open={wipe} onClose={() => setWipe(false)} label={t('profile.deleteDataTitle')}>
        <div className="stack">
          <h2 className="h2">{t('profile.deleteDataTitle')}</h2>
          <p className="muted" style={{ margin: 0 }}>{t('profile.deleteDataWill')}</p>
          <p className="muted" style={{ margin: 0 }}>{t('profile.deleteDataKept')}</p>
          <p className="muted" style={{ margin: 0 }}>{t('profile.deleteDataAccount')}</p>
          <label className="field"><span className="field__label">{t('profile.deleteDataType')}</span><input value={wipeWord} onChange={(e) => setWipeWord(e.target.value)} autoComplete="off" /></label>
          <div className="row"><button className="btn btn--ghost grow" onClick={() => setWipe(false)}>{t('common.cancel')}</button><button className="btn btn--danger grow" disabled={wipeWord !== 'DELETE' || wiping} onClick={wipeMyData}>{t('profile.deleteDataButton')}</button></div>
        </div>
      </Modal>
      <Toast text={toast} />
    </>
  );
}
