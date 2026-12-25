'use client';

/* Home / Around You (FR004, FR006, FR007, FR008, FR038 · UX04 · UI04).
 * [2026-12 layout] The member's next plan as one large photo (or the best event near them when there is
 * no plan), then the coming plans as a row of cards you swipe (2026-12-19; earlier a list by day and time). Ask, map and search open from the one search
 * button in the header. Circles, the summary and suggestions follow the list; on a wide screen they sit
 * in a column beside it.
 * [2026-10-06 first-run redesign, §9 Q2/Q5] Home is never just "quiet": when the member's own city has
 * little on, it also shows events in nearby cities and online events (each labelled as such), open
 * groups in their city, and ready-made ideas to start something. After the member has seen Home once,
 * an optional "What do you enjoy?" card asks for interests (Skip is always there). */

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';

import AgendaRow from '@/components/AgendaRow';
import InterestPicker from '@/components/InterestPicker';
import { TEMPLATES, TEMPLATE_FILL } from '@/lib/first-run';
import TopActions from '@/components/TopActions';
import { FORKHATRI_ENTRANCE_URL } from '@/lib/platform';
import HomeCircles from '@/components/HomeCircles';
import HomeRail from '@/components/HomeRail';
import JoinBurst from '@/components/JoinBurst';
import ListYourEvent from '@/components/ListYourEvent';
import NearCircles from '@/components/NearCircles';
import AnimatedEmoji from '@/components/AnimatedEmoji';
import ExposToExplore from '@/components/ExposToExplore';
import MapView from '@/components/MapView';
import PlanRail from '@/components/PlanRail';
import SlideTabs from '@/components/SlideTabs';
import { CardSkeleton, ErrorState } from '@/components/States';
import { api, ApiError, type AroundYou, type Card, type Circle, type Profile } from '@/lib/api';
import { useIdentity } from '@/lib/identity';

// [owner 2026-12-19] Today is chosen when Home opens, then Tomorrow, This week, All.
type Filter = 'today' | 'tomorrow' | 'week' | 'foryou' | 'all';
const FILTERS: Filter[] = ['today', 'tomorrow', 'week', 'foryou', 'all'];
const DAY_MS = 86_400_000;
const istDay = (v: string | number) => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Kolkata' }).format(new Date(v));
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
  const [filter, setFilterRaw] = useState<Filter>('today');
  const [dir, setDir] = useState<'next' | 'prev'>('next');
  const router = useRouter();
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

  // "Groups near you": open groups in the member's city they are not in yet.
  const [nearGroups, setNearGroups] = useState<Circle[] | null>(null);
  // The member's own circles with their cover and faces, for the tiles (the feed only carries names).
  const [myCircles, setMyCircles] = useState<Circle[] | null>(null);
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
  // Open circles in the member's city they are not in yet, as a grid with Join (shown whether or not they have circles of their own).
  const homeCity = (profile?.locality_city ?? '').toLowerCase();
  useEffect(() => {
    if (!signedIn) return;
    api<Circle[]>('/circles/mine').then(setMyCircles).catch(() => setMyCircles(null));
  }, [signedIn]);
  useEffect(() => {
    if (!signedIn || !homeCity) return;
    api<Circle[]>('/circles/discover')
      .then((list) => setNearGroups(list.filter((c) => !c.viewer_role && (c.locality_city ?? '').toLowerCase() === homeCity).slice(0, 4)))
      .catch(() => setNearGroups([]));
  }, [signedIn, homeCity]);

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
  // The photo row at the top: the hero, then up to three more coming events that have a photo.
  // [060] Highlights the Samaj reviewers picked come right after the member's own plan.
  const [highlights, setHighlights] = useState<Card[]>([]);
  useEffect(() => { if (signedIn) api<Card[]>('/discovery/main-events').then(setHighlights).catch(() => setHighlights([])); }, [signedIn]);
  const slides = useMemo(() => {
    if (!hero) return [];
    const picked = highlights.filter((c) => c.id !== hero.id).slice(0, 3);
    const seen = new Set([hero.id, ...picked.map((c) => c.id)]);
    const more = [...all, ...(data?.nearby ?? [])].filter((c) => c.cover_image_url && c.status !== 'cancelled' && !seen.has(c.id)).slice(0, Math.max(0, 3 - picked.length));
    return [hero, ...picked, ...more];
  }, [hero, all, data, highlights]);
  const heroLabel = !hero ? '' : !heroIsPlan ? hero.why_reason : hero.host_member_id === memberKey ? t('evp.youreHosting') : hero.viewer_status === 'going' ? t('detail.youreGoing') : t(`card.youAre.${hero.viewer_status}`);

  // What each of the member's circles has coming up, from the plans already on Home.
  const circleComing: Record<string, number> = {};
  const circleToday = new Set<string>();
  [...(hero ? [hero] : []), ...all].forEach((c) => {
    if (!c.circle_id || c.status === 'cancelled') return;
    circleComing[c.circle_id] = (circleComing[c.circle_id] ?? 0) + 1;
    if (istDay(c.time_start) === istDay(nowMs) || Date.parse(c.time_start) <= nowMs) circleToday.add(c.circle_id);
  });
  const tileCircles: Circle[] = myCircles && myCircles.length > 0 ? myCircles
    : (data?.circles ?? []).map((c) => ({ ...c, type_label: '', description: null, created_by_member_id: '', created_at: '', viewer_role: 'member', is_open: true }));
  const shown = all.filter((c) => {
    if (filter === 'today') return Date.parse(c.time_start) <= nowMs || istDay(c.time_start) === istDay(nowMs);
    if (filter === 'tomorrow') return istDay(c.time_start) === istDay(nowMs + DAY_MS);
    if (filter === 'week') return Date.parse(c.time_start) < nowMs + 7 * DAY_MS;
    if (filter === 'foryou') return !!c.matches_interest;
    return true;
  });
  const taken = new Set([hero?.id, ...all.map((c) => c.id)]);
  const wider = (list?: Card[]) => (filter === 'all' ? (list ?? []).filter((c) => !taken.has(c.id)) : []);
  const nearby = wider(data?.nearby);
  const online = wider(data?.online);
  const loaded = !!data && !!mine;
  // "For you" is only offered once the member has added interests (they filter by them).
  const filters = FILTERS.filter((f) => f !== 'foryou' || (profile?.interests.length ?? 0) > 0);
  const setFilter = (f: Filter) => {
    if (f === filter) return;
    setDir(filters.indexOf(f) > filters.indexOf(filter) ? 'next' : 'prev');
    setFilterRaw(f);
  };
  // An empty Today points to the next choice that has something (Tomorrow, then This week, then All).
  const countFor = (f: Filter) => all.filter((c) => (f === 'today' ? Date.parse(c.time_start) <= nowMs || istDay(c.time_start) === istDay(nowMs)
    : f === 'tomorrow' ? istDay(c.time_start) === istDay(nowMs + DAY_MS) : f === 'week' ? Date.parse(c.time_start) < nowMs + 7 * DAY_MS : f === 'foryou' ? !!c.matches_interest : true)).length;
  const nextFilled = filters.slice(filters.indexOf(filter) + 1).map((f) => ({ f, n: countFor(f) })).find((x) => x.n > 0) ?? null;
  const stepFilter = (step: 1 | -1) => {
    const next = filters[filters.indexOf(filter) + step];
    if (next) setFilter(next);
  };
  // Every plan on Home that has a place, for the map at the end.
  const mapList = [...(hero ? [hero] : []), ...all, ...nearby].filter((c) => c.lat !== null && c.lng !== null && c.status !== 'cancelled');
  const mapKey = mapList.map((c) => c.id).join(',');
  // Same plans, same array: the map only re-fits when the set of plans changes.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const mapCards = useMemo(() => mapList, [mapKey]);
  const [mapPick, setMapPick] = useState<Card | null>(null);

  // Join a free event straight from the list. Anything that needs more (a ticket, a question, a full event)
  // still goes through the event page; if the quick join is refused, the page opens so nothing is lost.
  const [joined, setJoined] = useState<Record<string, string>>({});
  const canQuickJoin = (c: Card) => c.price_paise == null && c.status !== 'cancelled' && !c.viewer_status && c.host_member_id !== memberKey && c.spots_left !== 0;
  const quickJoin = async (c: Card) => {
    try {
      const r = await api<{ status: string }>(`/occurrences/${c.id}/participation`, { body: { status: 'going' }, idempotent: true });
      if (r.status === 'cancelled') { router.push(`/a/${c.slug}`); return false; }
      setJoined((j) => ({ ...j, [c.id]: r.status }));
      return r.status === 'going';
    } catch { router.push(`/a/${c.slug}`); return false; }
  };
  // After a quick join the card's count goes up by one at once (it rolls in), before the next refresh.
  const bumped = (c: Card): Card => (joined[c.id] === 'going' ? { ...c, going_count: c.going_count + 1 } : c);
  const joinAction = (c: Card) => canQuickJoin(c) ? (
    <JoinBurst label={t('circles.join')} doneLabel={t(`card.youAre.${joined[c.id] ?? 'going'}`)} done={!!joined[c.id]} onJoin={() => quickJoin(c)} />
  ) : undefined;
  const filterLabel: Record<Filter, string> = { today: t('home.today'), tomorrow: t('home.tomorrow'), week: t('homeMore.thisWeek'), foryou: t('homeMore.forYou'), all: t('circles.all') };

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
          {loaded && hero && <HomeRail slides={slides.map((c) => ({ card: c, label: c.id === hero.id ? heroLabel : c.why_reason }))} />}
          {loaded && !hero && (
            <>
              <p className="hm-none" role="status">{t('homeMore.nothingYet', { locality: data.viewer_locality })}</p>
              {startOne}
            </>
          )}

          {loaded && all.length > 0 && (
            <SlideTabs label={t('homeMore.showPlans')} items={filters.map((f) => ({ key: f, label: filterLabel[f] }))} value={filter} onChange={setFilter} />
          )}
          {loaded && all.length > 0 && (
            <div key={filter} className={`hm-list hm-list--${dir}`}>
              {shown.length === 0 && (
                <div className="row hm-empty" style={{ gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
                  <AnimatedEmoji emoji="✨" size={28} />
                  <p className="caption" role="status" style={{ margin: 0 }}>{filter === 'today' ? t('homeMore.nothingToday') : filter === 'tomorrow' ? t('homeMore.nothingTomorrow') : filter === 'foryou' ? t('homeMore.nothingForYou') : t('homeMore.filterEmpty')}</p>
                  {nextFilled && <button type="button" className="link" onClick={() => setFilter(nextFilled.f)}>{filterLabel[nextFilled.f]} ({nextFilled.n}) ›</button>}
                </div>
              )}
              {shown.length > 0 && <PlanRail cards={shown.map(bumped)} action={joinAction} onEdge={stepFilter} />}
            </div>
          )}

          {/* [owner 2026-12-19] Expos: big fairs with many stalls, listed by organisers and checked by the Samaj. */}
          {loaded && <ExposToExplore />}

          {/* [Q5] A quiet Home widens, and says plainly where each thing is. */}
          {loaded && nearby.length > 0 && (
            <section className="hm-day fade-in">
              <h2 className="hm-h">{t('homeMore.nearbyTitle', { city: data.viewer_city ?? data.viewer_locality })}</h2>
              <p className="caption" style={{ margin: 0 }}>{t('homeMore.nearbyNote')}</p>
              <PlanRail cards={nearby} action={joinAction} />
            </section>
          )}
          {loaded && online.length > 0 && (
            <section className="hm-day fade-in">
              <h2 className="hm-h">{t('homeMore.onlineTitle')}</h2>
              <p className="caption" style={{ margin: 0 }}>{t('homeMore.onlineNote')}</p>
              <PlanRail cards={online} />
            </section>
          )}

          {/* [2026-12-19 owner] Plans on the map: each pin is the plan's photo; tap one to see it here and join. */}
          {loaded && mapCards.length > 0 && (
            <section className="hm-day fade-in">
              <div className="row row--between"><h2 className="hm-h">{t('homeMore.onMap')}</h2><Link href="/discover?mode=map" className="link caption">{t('homeMore.openMap')} ›</Link></div>
              <p className="caption" style={{ margin: 0 }}>{t('homeMore.onMapHint')}</p>
              <MapView cards={mapCards} selectedId={mapPick?.id ?? null} onSelect={setMapPick} height={300} minHeight={260} label={t('homeMore.onMap')} />
              {mapPick && <div key={mapPick.id} className="hm-mappick"><AgendaRow card={mapPick} showDay why morph={false} action={joinAction(mapPick)} /></div>}
            </section>
          )}
        </div>

        <div className="hm-side">
          {data && tileCircles.length > 0 && <HomeCircles circles={tileCircles} coming={circleComing} today={circleToday} />}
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
          {data && nearGroups && nearGroups.length > 0 && <NearCircles circles={nearGroups} title={t('homeMore.groupsNear')} seeAll={t('home.seeAll')} />}
          {hero && startOne}
          {/* [060] Members pass the "List your event" link to outside organisers (expos, festivals, workshops). */}
          {data && <ListYourEvent />}
        </div>
      </main>
      <Link href="/create" className={`fab fab--extended${compactFab || all.length > 0 ? ' fab--compact' : ''}`} aria-label={t('home.makeSomething')}>
        <span className="fab__plus" aria-hidden="true">+</span>
        <span className="fab__label">{t('home.makeSomething')}</span>
      </Link>
    </>
  );
}
