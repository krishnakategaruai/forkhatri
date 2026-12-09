'use client';

/* Home / Around You (FR004, FR006, FR007, FR008, FR038 · UX04 · UI04).
 * [2026-12 layout] The member's next plan as one large photo (or the best event near them when there is
 * no plan), then the coming days as a list by day and time. Ask, map and search open from the one search
 * button in the header. Circles, the summary and suggestions follow the list; on a wide screen they sit
 * in a column beside it.
 * [2026-10-06 first-run redesign, §9 Q2/Q5] Home is never just "quiet": when the member's own city has
 * little on, it also shows events in nearby cities and online events (each labelled as such), open
 * groups in their city, and ready-made ideas to start something. After the member has seen Home once,
 * an optional "What do you enjoy?" card asks for interests (Skip is always there). */

import Link from 'next/link';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';

import AgendaRow from '@/components/AgendaRow';
import InterestPicker from '@/components/InterestPicker';
import { TEMPLATES, TEMPLATE_FILL } from '@/lib/first-run';
import TopActions from '@/components/TopActions';
import { FORKHATRI_ENTRANCE_URL } from '@/lib/platform';
import NextPlan from '@/components/NextPlan';
import { CardSkeleton, ErrorState } from '@/components/States';
import { api, ApiError, type AroundYou, type Card, type Circle, type Profile } from '@/lib/api';
import { formatDayLabel, initials } from '@/lib/format';
import { useIdentity } from '@/lib/identity';

type Filter = 'all' | 'today' | 'weekend' | 'circles';
const FILTERS: Filter[] = ['all', 'today', 'weekend', 'circles'];
const DAY_MS = 86_400_000;
const istDay = (v: string | number) => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Kolkata' }).format(new Date(v));
const istWeekday = (v: string | number) => new Intl.DateTimeFormat('en-US', { timeZone: 'Asia/Kolkata', weekday: 'short' }).format(new Date(v));
// No end time given: an event counts as on for two hours, the same rule as the LIVE label.
const endOf = (c: Card) => (c.time_end ? Date.parse(c.time_end) : Date.parse(c.time_start) + 2 * 3600 * 1000);

export default function HomePage() {
  const { t, i18n } = useTranslation();
  const { identity, profile, setProfile } = useIdentity();
  const hour = new Date().getHours();
  const greetKey = hour < 12 ? 'home.greetMorning' : hour < 17 ? 'home.greetAfternoon' : 'home.greetEvening';
  const firstName = (identity?.display_name ?? '').split(' ')[0];
  const [data, setData] = useState<AroundYou | null>(null);
  const [mine, setMine] = useState<Card[] | null>(null); // what I'm going to or hosting (FR026)
  const [filter, setFilter] = useState<Filter>('all');
  const [error, setError] = useState(false);
  const [compactFab, setCompactFab] = useState(false);
  const [digest, setDigest] = useState<string[] | null>(null);
  // "Here, right now": a one-shot device position that changes what you *see*, not your profile (FR038/FR041). No background tracking.
  const [here, setHere] = useState<{ lat: number; lng: number } | null>(() => { try { const v = sessionStorage.getItem('milavn.here'); return v ? JSON.parse(v) : null; } catch { return null; } });
  const [locating, setLocating] = useState(false);
  const [hereFailed, setHereFailed] = useState(false);
  const locateHere = () => {
    setHereFailed(false);
    if (!navigator.geolocation) { setHereFailed(true); return; }
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => { const h = { lat: pos.coords.latitude, lng: pos.coords.longitude }; try { sessionStorage.setItem('milavn.here', JSON.stringify(h)); } catch { /* ignore */ } setHere(h); setLocating(false); },
      // Denied or timed out: say so instead of quietly doing nothing (the home place stays in use).
      () => { setLocating(false); setHereFailed(true); }, { timeout: 8000 },
    );
  };

  // [Q2] The optional interests card: shown from the member's second look at Home onwards, while they
  // have no interests and have not skipped it. A per-device convenience; the interests themselves are saved on the server.
  const memberKey = identity?.member_id ?? '';
  const [nudge, setNudge] = useState(false);
  const [picks, setPicks] = useState<string[]>([]);
  const [savingPicks, setSavingPicks] = useState(false);
  const [nudgeNote, setNudgeNote] = useState<string | null>(null);
  const noInterests = !!profile && profile.interests.length === 0;
  // "Seen before" means a Home view that started before this one (an effect may run twice for one view).
  const [mountedAt] = useState(() => Date.now());
  useEffect(() => {
    if (!memberKey || !noInterests) return;
    try {
      const key = `milavn.homeSeen.${memberKey}`;
      const seenAt = Number(localStorage.getItem(key) ?? '0');
      const skipped = localStorage.getItem(`milavn.interestsSkipped.${memberKey}`) === '1';
      if (seenAt > 0 && seenAt < mountedAt && !skipped) setNudge(true);
      if (!seenAt) localStorage.setItem(key, String(Date.now()));
    } catch { /* storage blocked: the card simply never shows; interests stay on Profile */ }
  }, [memberKey, noInterests, mountedAt]);
  const skipNudge = () => { try { localStorage.setItem(`milavn.interestsSkipped.${memberKey}`, '1'); } catch { /* ignore */ } setNudge(false); };
  const savePicks = async () => {
    setSavingPicks(true); setNudgeNote(null);
    try {
      setProfile(await api<Profile>('/profile/interests', { method: 'PUT', body: { interests: picks } }));
      setNudge(false);
    } catch (e) { setNudgeNote(e instanceof ApiError ? e.message : t('state.error')); }
    finally { setSavingPicks(false); }
  };

  // "Groups near you": open groups in the member's city they are not in yet, while they have none of their own.
  const [nearGroups, setNearGroups] = useState<Circle[] | null>(null);
  const clearHere = () => { try { sessionStorage.removeItem('milavn.here'); } catch { /* ignore */ } setHere(null); };

  // "Make something happen" (thesis §71) is a principle, so the button says
  // so; it folds to "+" once the person is reading cards.
  useEffect(() => {
    const onScroll = () => setCompactFab(window.scrollY > 160);
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  const load = useCallback(() => {
    setError(false);
    const qs = here ? `?lat=${here.lat}&lng=${here.lng}` : '';
    api<AroundYou>(`/discovery/around-you${qs}`).then(setData).catch(() => setError(true));
    api<Card[]>('/calendar/personal').then(setMine).catch(() => setMine([]));
    api<{ lines: string[] }>(`/discovery/digest${qs}`).then((d) => setDigest(d.lines)).catch(() => setDigest(null));
  }, [here]);
  // Refetch when the member or their home locality changes, not whenever the
  // profile object is replaced (that fetched the same feed twice on launch).
  const signedIn = Boolean(identity && profile);
  const homeKey = profile ? `${profile.member_id}|${profile.locality_city}|${profile.locality_zone ?? ''}|${profile.locality_locality ?? ''}` : '';
  useEffect(() => { if (signedIn) load(); }, [signedIn, homeKey, load]);
  const hasOwnCircles = data ? data.circles.length > 0 : true;
  const homeCity = (profile?.locality_city ?? '').toLowerCase();
  useEffect(() => {
    if (!signedIn || hasOwnCircles || !homeCity) return;
    api<Circle[]>('/circles/discover')
      .then((list) => setNearGroups(list.filter((c) => !c.viewer_role && (c.locality_city ?? '').toLowerCase() === homeCity).slice(0, 3)))
      .catch(() => setNearGroups([]));
  }, [signedIn, hasOwnCircles, homeCity]);

  const [nowMs, setNowMs] = useState(() => Date.now());
  useEffect(() => { const id = setInterval(() => setNowMs(Date.now()), 60000); return () => clearInterval(id); }, []);

  const { hero, heroIsPlan, all } = useMemo(() => {
    if (!data || !mine) return { hero: null, heroIsPlan: false, all: [] as Card[] };
    const on = (c: Card) => endOf(c) > nowMs;
    const ranked = [...data.today, ...data.tomorrow, ...data.weekend, ...data.later].filter(on);
    const own = mine.filter(on);
    const plan = own.find((c) => c.status !== 'cancelled' && (c.host_member_id === memberKey || ['going', 'checked_in', 'waitlisted'].includes(c.viewer_status ?? '')));
    const best = [...ranked, ...(data.nearby ?? []), ...(data.online ?? [])].find((c) => c.status !== 'cancelled' && on(c));
    const top = plan ?? best ?? null;
    const byId = new Map([...ranked, ...own].map((c) => [c.id, c]));
    if (top) byId.delete(top.id);
    return { hero: top, heroIsPlan: !!plan, all: [...byId.values()].sort((a, b) => Date.parse(a.time_start) - Date.parse(b.time_start)) };
  }, [data, mine, nowMs, memberKey]);
  const heroLabel = !hero ? '' : !heroIsPlan ? hero.why_reason : hero.host_member_id === memberKey ? t('evp.youreHosting') : hero.viewer_status === 'going' ? t('detail.youreGoing') : t(`card.youAre.${hero.viewer_status}`);

  const circleIds = new Set((data?.circles ?? []).map((c) => c.id));
  const shown = all.filter((c) => {
    if (filter === 'today') return Date.parse(c.time_start) <= nowMs || istDay(c.time_start) === istDay(nowMs);
    if (filter === 'weekend') return ['Sat', 'Sun'].includes(istWeekday(c.time_start)) && Date.parse(c.time_start) < nowMs + 7 * DAY_MS;
    if (filter === 'circles') return !!c.circle_id && circleIds.has(c.circle_id);
    return true;
  });
  const days: { key: string; title: string; live: boolean; cards: Card[] }[] = [];
  shown.forEach((c) => {
    const live = Date.parse(c.time_start) <= nowMs && c.status !== 'cancelled';
    const key = live ? 'live' : istDay(c.time_start);
    let g = days.find((d) => d.key === key);
    if (!g) {
      g = { key, live, title: live ? t('home.happeningNow') : key === istDay(nowMs + DAY_MS) ? t('home.tomorrow') : formatDayLabel(c.time_start, i18n.language), cards: [] };
      days.push(g);
    }
    g.cards.push(c);
  });
  const taken = new Set([hero?.id, ...all.map((c) => c.id)]);
  const wider = (list?: Card[]) => (filter === 'all' ? (list ?? []).filter((c) => !taken.has(c.id)) : []);
  const nearby = wider(data?.nearby);
  const online = wider(data?.online);
  const loaded = !!data && !!mine;
  const filterLabel: Record<Filter, string> = { all: t('circles.all'), today: t('home.today'), weekend: t('home.weekend'), circles: t('home.yourCircles') };

  const startOne = data && (data.quiet || !hero) && (
    <section className="stack fade-in" style={{ gap: 10 }}>
      <h2 className="hm-h">{t('homeMore.startOne')}</h2>
      <div className="hm-start">
        {TEMPLATES.map((k) => (
          <Link key={k} href={`/create?template=${k}`}>
            <span aria-hidden="true">{TEMPLATE_FILL[k].icon}</span>{t(`homeMore.tpl.${k}`)}
          </Link>
        ))}
      </div>
    </section>
  );

  return (
    <>
      <header className="topbar hm-top">
        <div className="hm-place">
          {/* [ParentApp TR16] Milavn sits inside ForKhatri: a breadcrumb-style way back to the hub (phones; the desktop rail has its own). */}
          <span className="hm-crumb">
            <a href={`${FORKHATRI_ENTRANCE_URL}/`} className="hub-eyebrow" aria-label={t('platform.backToHub')}>‹ {t('platform.hub')}</a>
            <span aria-hidden="true">/</span><span>{t('app.name')}</span>
          </span>
          <h1 className="truncate">{data ? data.viewer_locality : t('app.name')}</h1>
          {data && (
            <button type="button" className="herechip" onClick={here ? clearHere : locateHere} disabled={locating} aria-live="polite">
              📍 {locating ? t('home.locating') : here ? `${t('home.hereNow')} ×` : t('home.useHere')}
            </button>
          )}
        </div>
        <TopActions search people />
      </header>
      <main className="screen hm">
        <div className="hm-main">
          <p className="hm-hi">{t(greetKey)}{firstName ? `, ${firstName}` : ''}</p>
          {hereFailed && data && <p className="caption" role="status" style={{ margin: 0 }}>{t('homeMore.hereFailed', { locality: data.viewer_locality })}</p>}
          {error && <ErrorState onRetry={load} />}
          {!loaded && !error && <CardSkeleton count={2} />}
          {loaded && hero && <NextPlan card={hero} label={heroLabel} />}
          {loaded && !hero && (
            <>
              <p className="hm-none" role="status">{t('homeMore.nothingYet', { locality: data.viewer_locality })}</p>
              {startOne}
            </>
          )}

          {loaded && all.length > 0 && (
            <div className="chips chips--scroll">
              {FILTERS.filter((f) => f !== 'circles' || circleIds.size > 0).map((f) => (
                <button key={f} type="button" className="chip" aria-pressed={filter === f} onClick={() => setFilter(f)}>{filterLabel[f]}</button>
              ))}
            </div>
          )}
          {loaded && all.length > 0 && shown.length === 0 && <p className="caption" role="status" style={{ margin: 0 }}>{t('homeMore.filterEmpty')}</p>}
          {loaded && days.map((d) => (
            <section key={d.key} className="hm-day fade-in">
              <h2 className="hm-h">{d.live && <><span className="live-dot" aria-hidden="true" /> </>}{d.title}</h2>
              {d.cards.map((c) => <AgendaRow key={c.id} card={c} />)}
            </section>
          ))}

          {/* [Q5] A quiet Home widens, and says plainly where each thing is. */}
          {loaded && nearby.length > 0 && (
            <section className="hm-day fade-in">
              <h2 className="hm-h">{t('homeMore.nearbyTitle', { city: data.viewer_city ?? data.viewer_locality })}</h2>
              <p className="caption" style={{ margin: 0 }}>{t('homeMore.nearbyNote')}</p>
              {nearby.map((c) => <AgendaRow key={c.id} card={c} showDay />)}
            </section>
          )}
          {loaded && online.length > 0 && (
            <section className="hm-day fade-in">
              <h2 className="hm-h">{t('homeMore.onlineTitle')}</h2>
              <p className="caption" style={{ margin: 0 }}>{t('homeMore.onlineNote')}</p>
              {online.map((c) => <AgendaRow key={c.id} card={c} showDay />)}
            </section>
          )}
        </div>

        <div className="hm-side">
          {data && data.circles.length > 0 && (
            <section className="stack" style={{ gap: 10 }}>
              <div className="row row--between"><h2 className="hm-h">{t('home.yourCircles')}</h2><Link href="/circles" className="link caption">{t('home.seeAll')} ›</Link></div>
              <div className="strip">
                {data.circles.map((c) => (
                  <Link key={c.id} href={`/circles/${c.id}`} className="strip__item">
                    <span className="strip__ring strip__ring--fresh"><div>{initials(c.name)}</div></span>
                    <span className="strip__label">{c.name}</span>
                  </Link>
                ))}
              </div>
            </section>
          )}
          {digest && digest.length > 0 && (
            <div className="digest fade-in" aria-label={t('digest.label')}>
              {digest.map((l) => <div key={l} className="digest__line"><span aria-hidden="true">✦</span><span>{l}</span></div>)}
            </div>
          )}
          {nudge && (
            <section className="card nudge fade-in" aria-labelledby="nudge-title">
              <div className="stack" style={{ gap: 12, padding: 16 }}>
                <div>
                  <h2 id="nudge-title" className="h2" style={{ margin: 0 }}>{t('homeMore.enjoyTitle')}</h2>
                  <p className="caption" style={{ margin: '4px 0 0' }}>{t('homeMore.enjoyBody')}</p>
                </div>
                <InterestPicker value={picks} onChange={setPicks} />
                {nudgeNote && <p className="field__error" role="alert" style={{ margin: 0 }}>{nudgeNote}</p>}
                <div className="row" style={{ gap: 8 }}>
                  <button type="button" className="btn btn--ghost" onClick={skipNudge}>{t('homeMore.skip')}</button>
                  <button type="button" className="btn btn--primary grow" disabled={picks.length === 0 || savingPicks} onClick={savePicks}>{savingPicks ? t('firstRun.saving') : t('common.done')}</button>
                </div>
              </div>
            </section>
          )}
          {data && nearGroups && nearGroups.length > 0 && (
            <section className="stack fade-in" style={{ gap: 8 }}>
              <div className="row row--between"><h2 className="hm-h">{t('homeMore.groupsNear')}</h2><Link href="/circles" className="link caption">{t('home.seeAll')} ›</Link></div>
              <div className="list">
                {nearGroups.map((c) => (
                  <Link key={c.id} href={`/circles/${c.id}`} className="lrow lrow--tap">
                    <span className="grow" style={{ minWidth: 0 }}>
                      <b className="truncate" style={{ display: 'block' }}>{c.name}</b>
                      <span className="caption">{[c.locality_label, t('chapter.members', { count: c.member_count }), c.women_only ? t('group.womenOnly') : null].filter(Boolean).join(' · ')}</span>
                    </span>
                    <span className="muted" aria-hidden="true">›</span>
                  </Link>
                ))}
              </div>
            </section>
          )}
          {hero && startOne}
        </div>
      </main>
      <Link href="/create" className={`fab fab--extended${compactFab || all.length > 0 ? ' fab--compact' : ''}`} aria-label={t('home.makeSomething')}>
        <span className="fab__plus" aria-hidden="true">+</span>
        <span className="fab__label">{t('home.makeSomething')}</span>
      </Link>
    </>
  );
}
