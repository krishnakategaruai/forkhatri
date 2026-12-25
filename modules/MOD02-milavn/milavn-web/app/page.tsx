'use client';

/* Home (FR004, FR006-FR008, FR038 · UX04 · UI04).
 * [25 Dec 2026, owner: "people connect to Milavn, and its simpleness"] Milavn is a community app, so Home is
 * about the member's people, in one order that never changes:
 *   1. my circles   2. my next plan   3. what my circles are saying   4. what's on near me   5. ways to explore.
 * Someone with no circle yet gets one job in place of 1 and 3: find your people (pick interests, join).
 * The map, the digest and the listing invite left Home; the map and "list an event" are one tap away at the end.
 * A quiet city still widens to nearby and online plans, each labelled (Q5 2026-10-06). */

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';

import InterestPicker from '@/components/InterestPicker';
import { TEMPLATES, TEMPLATE_FILL } from '@/lib/first-run';
import TopActions from '@/components/TopActions';
import { FORKHATRI_ENTRANCE_URL } from '@/lib/platform';
import HomeCircles from '@/components/HomeCircles';
import HomePosts, { type HomePost } from '@/components/HomePosts';
import MakeSheet from '@/components/MakeSheet';
import NextPlan from '@/components/NextPlan';
import JoinBurst from '@/components/JoinBurst';
import NearCircles from '@/components/NearCircles';
import AnimatedEmoji from '@/components/AnimatedEmoji';
import ExposToExplore from '@/components/ExposToExplore';
import PlanRail from '@/components/PlanRail';
import SlideTabs from '@/components/SlideTabs';
import { CardSkeleton, ErrorState } from '@/components/States';
import { api, ApiError, resolveMediaUrl, type AroundYou, type Card, type Circle, type Profile } from '@/lib/api';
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
  const firstName = (identity?.display_name ?? '').split(' ')[0];
  const [data, setData] = useState<AroundYou | null>(null);
  const [mine, setMine] = useState<Card[] | null>(null); // what I'm going to or hosting (FR026)
  const [picked, setFilterRaw] = useState<Filter | null>(null);
  const [dir, setDir] = useState<'next' | 'prev'>('next');
  const router = useRouter();
  const [error, setError] = useState(false);
  const [compactFab, setCompactFab] = useState(false);
  const [feed, setFeed] = useState<{ posts: HomePost[]; reactions: string[] } | null>(null);
  const [make, setMake] = useState<'choose' | 'post' | null>(null);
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

  // Interests are asked only of someone with no circle and no interests, and Skip is remembered on this device.
  const memberKey = identity?.member_id ?? '';
  const [picks, setPicks] = useState<string[]>([]);
  const [savingPicks, setSavingPicks] = useState(false);
  const [nudgeNote, setNudgeNote] = useState<string | null>(null);
  const skipKey = `milavn.interestsSkipped.${memberKey}`;
  const [skipped, setSkipped] = useState(false);
  const noInterests = !!profile && profile.interests.length === 0 && !skipped && !(() => { try { return localStorage.getItem(skipKey) === '1'; } catch { return false; } })();
  const skipNudge = () => { try { localStorage.setItem(skipKey, '1'); } catch { /* ignore */ } setSkipped(true); };
  const savePicks = async () => {
    setSavingPicks(true); setNudgeNote(null);
    try {
      setProfile(await api<Profile>('/profile/interests', { method: 'PUT', body: { interests: picks } }));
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
    api<{ posts: HomePost[]; reactions: string[] }>('/home/posts').then(setFeed).catch(() => setFeed({ posts: [], reactions: [] }));
  }, [here]);
  // Refetch when the member or their home locality changes, not whenever the
  // profile object is replaced (that fetched the same feed twice on launch).
  const signedIn = Boolean(identity && profile);
  const homeKey = profile ? `${profile.member_id}|${profile.locality_city}|${profile.locality_zone ?? ''}|${profile.locality_locality ?? ''}` : '';
  useEffect(() => { if (signedIn) load(); }, [signedIn, homeKey, load]);
  // Open circles in the member's city they are not in yet, as a grid with Join (shown whether or not they have circles of their own).
  const interests = (profile?.interests ?? []).join(',');
  const homeCity = (profile?.locality_city ?? '').toLowerCase();
  const loadCircles = useCallback(() => { api<Circle[]>('/circles/mine').then(setMyCircles).catch(() => setMyCircles([])); }, []);
  useEffect(() => { if (signedIn) loadCircles(); }, [signedIn, loadCircles]);
  // Joined from Home: its tile, posts and plans arrive at once.
  const onJoined = () => { loadCircles(); load(); window.scrollTo({ top: 0, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); };
  useEffect(() => {
    if (!signedIn || !homeCity) return;
    const likes = (c: Circle) => !!c.topic && interests.split(',').includes(c.topic);
    api<Circle[]>('/circles/discover')
      .then((list) => setNearGroups(list.filter((c) => !c.viewer_role && (c.locality_city ?? '').toLowerCase() === homeCity).sort((a, b) => Number(likes(b)) - Number(likes(a))).slice(0, 4)))
      .catch(() => setNearGroups([]));
  }, [signedIn, homeCity, interests]);

  const [nowMs, setNowMs] = useState(() => Date.now());
  useEffect(() => { const id = setInterval(() => setNowMs(Date.now()), 60000); return () => clearInterval(id); }, []);

  // [060] Main events the Samaj reviewers picked count among what is on, even from outside the member's area.
  const [highlights, setHighlights] = useState<Card[]>([]);
  useEffect(() => { if (signedIn) api<Card[]>('/discovery/main-events').then(setHighlights).catch(() => setHighlights([])); }, [signedIn]);
  const { hero, heroIsPlan, all } = useMemo(() => {
    if (!data || !mine) return { hero: null, heroIsPlan: false, all: [] as Card[] };
    const on = (c: Card) => endOf(c) > nowMs;
    const ranked = [...data.today, ...data.tomorrow, ...data.weekend, ...data.later].filter(on);
    const own = mine.filter(on);
    const plan = own.find((c) => c.status !== 'cancelled' && (c.host_member_id === memberKey || ['going', 'checked_in', 'waitlisted'].includes(c.viewer_status ?? '')));
    const best = [...ranked, ...(data.nearby ?? []), ...(data.online ?? [])].find((c) => c.status !== 'cancelled' && on(c));
    const top = plan ?? best ?? null;
    const byId = new Map([...highlights.filter(on), ...ranked, ...own].map((c) => [c.id, c]));
    if (top) byId.delete(top.id);
    return { hero: top, heroIsPlan: !!plan, all: [...byId.values()].sort((a, b) => Date.parse(a.time_start) - Date.parse(b.time_start)) };
  }, [data, mine, nowMs, memberKey, highlights]);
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
  const inFilter = (c: Card, f: Filter) => {
    if (f === 'today') return Date.parse(c.time_start) <= nowMs || istDay(c.time_start) === istDay(nowMs);
    if (f === 'tomorrow') return istDay(c.time_start) === istDay(nowMs + DAY_MS);
    if (f === 'week') return Date.parse(c.time_start) < nowMs + 7 * DAY_MS;
    if (f === 'foryou') return !!c.matches_interest;
    return true;
  };
  // "For you" is only offered once the member has added interests (they filter by them).
  const filters = FILTERS.filter((f) => f !== 'foryou' || (profile?.interests.length ?? 0) > 0);
  const countFor = (f: Filter) => all.filter((c) => inFilter(c, f)).length;
  // Home opens on the first choice that has something, so nobody is greeted by "Nothing on today".
  const filter: Filter = picked ?? filters.find((f) => countFor(f) > 0) ?? 'today';
  const shown = all.filter((c) => inFilter(c, filter));
  const taken = new Set([hero?.id, ...all.map((c) => c.id)]);
  const further = [...(data?.nearby ?? []), ...(data?.online ?? [])].filter((c) => !taken.has(c.id));
  const loaded = !!data && !!mine && myCircles !== null && feed !== null;
  const setFilter = (f: Filter) => {
    if (f === filter) return;
    setDir(filters.indexOf(f) > filters.indexOf(filter) ? 'next' : 'prev');
    setFilterRaw(f);
  };
  const nextFilled = filters.slice(filters.indexOf(filter) + 1).map((f) => ({ f, n: countFor(f) })).find((x) => x.n > 0) ?? null;
  const stepFilter = (step: 1 | -1) => {
    const next = filters[filters.indexOf(filter) + step];
    if (next) setFilter(next);
  };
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

  const placeName = data?.viewer_locality ?? '';
  const suggested = (nearGroups ?? []).filter((c) => !tileCircles.some((m) => m.id === c.id));
  const nearCard = suggested.length > 0;
  return (
    <>
      <header className="topbar hm-top">
        <div className="hm-place">
          {/* [ParentApp TR16] Milavn sits inside ForKhatri: a breadcrumb-style way back to the hub (phones; the desktop rail has its own). */}
          <span className="hm-crumb">
            <a href={`${FORKHATRI_ENTRANCE_URL}/`} className="hub-eyebrow" aria-label={t('platform.backToHub')}>‹ {t('platform.hub')}</a>
            <span aria-hidden="true">/</span><span>{t('app.name')}</span>
          </span>
          <h1 className="truncate">{firstName ? t('homeMore.hello', { name: firstName }) : t('app.name')}</h1>
          {data && (
            <button type="button" className="herechip" onClick={here ? clearHere : locateHere} disabled={locating} aria-live="polite" aria-label={`${placeName}. ${t('home.useHere')}`}>
              📍 {locating ? t('home.locating') : here ? `${placeName} · ${t('home.hereNow')} ×` : placeName}
            </button>
          )}
        </div>
        <TopActions search people />
      </header>
      <main className="screen hm hm2">
        {hereFailed && data && <p className="caption hm2__wide" role="status" style={{ margin: 0 }}>{t('homeMore.hereFailed', { locality: placeName })}</p>}
        {error && <div className="hm2__wide"><ErrorState onRetry={load} /></div>}
        {!loaded && !error && <div className="hm2__wide"><CardSkeleton count={2} /></div>}

        {loaded && (
          <div className="hm2__circles">
            {tileCircles.length > 0 ? <HomeCircles circles={tileCircles} coming={circleComing} today={circleToday} /> : (
              <section className="find fade-in" aria-labelledby="find-title">
                <span className="find__emo" aria-hidden="true">👋</span>
                <h2 id="find-title">{t('findPeople.title')}</h2>
                <p>{t(noInterests ? 'findPeople.pick' : nearCard ? 'findPeople.join' : 'findPeople.none', { place: data.viewer_city ?? placeName })}</p>
                {noInterests ? (
                  <>
                    <InterestPicker value={picks} onChange={setPicks} />
                    {nudgeNote && <p className="field__error" role="alert" style={{ margin: 0 }}>{nudgeNote}</p>}
                    <div className="row" style={{ gap: 8 }}>
                      <button type="button" className="btn btn--ghost" onClick={skipNudge}>{t('homeMore.skip')}</button>
                      {picks.length > 0 && <button type="button" className="btn btn--primary grow" disabled={savingPicks} onClick={savePicks}>{savingPicks ? t('firstRun.saving') : t('findPeople.show')}</button>}
                    </div>
                  </>
                ) : !nearCard && <Link href="/circles?create=1" className="btn btn--primary">{t('findPeople.start')}</Link>}
              </section>
            )}
            {!noInterests && tileCircles.length === 0 && nearCard && <NearCircles circles={suggested} title={t('homeMore.groupsNear')} seeAll={t('home.seeAll')} onJoined={onJoined} />}
          </div>
        )}

        {loaded && (
          <div className="hm2__main">
            {hero ? (
              <section className="stack" style={{ gap: 10 }}>
                <div className="row row--between"><h2 className="hm-h">{t(heroIsPlan ? 'homeMore.nextPlan' : 'homeMore.joinThis')}</h2>{heroIsPlan && <Link href="/calendar" className="link caption">{t('homeMore.allPlans')} ›</Link>}</div>
                <NextPlan card={bumped(hero)} label={heroLabel} />
                {!heroIsPlan && joinAction(hero)}
              </section>
            ) : (
              <>
                <p className="hm-none" role="status">{t('homeMore.nothingYet', { locality: placeName })}</p>
                {startOne}
              </>
            )}

            {tileCircles.length > 0 && <HomePosts posts={feed.posts} reactions={feed.reactions} circles={tileCircles} me={memberKey} myPhoto={resolveMediaUrl(profile?.photo_url ?? identity?.avatar ?? null)} onWrite={() => (tileCircles.length === 1 ? router.push(`/circles/${tileCircles[0].id}?write=1`) : setMake('post'))} />}

            {all.length > 0 && (
              <section className="stack" style={{ gap: 12 }}>
                <h2 className="hm-h">{t('homeMore.whatsOn', { place: placeName })}</h2>
                <SlideTabs label={t('homeMore.showPlans')} items={filters.map((f) => ({ key: f, label: filterLabel[f] }))} value={filter} onChange={setFilter} />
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
              </section>
            )}

            {/* [Q5] A quiet Home widens; each card says where it is. */}
            {further.length > 0 && (
              <section className="stack fade-in" style={{ gap: 10 }}>
                <h2 className="hm-h">{t('homeMore.further')}</h2>
                <PlanRail cards={further} action={joinAction} />
              </section>
            )}

            {/* [owner 2026-12-19] Expos: big fairs with many stalls; shows only while there is one. */}
            <ExposToExplore />
          </div>
        )}

        {loaded && (
          <div className="hm2__more">
            {tileCircles.length > 0 && nearCard && <NearCircles circles={suggested.slice(0, 2)} title={t('homeMore.moreCircles')} seeAll={t('home.seeAll')} onJoined={onJoined} />}
            <nav className="xpl" aria-label={t('homeMore.explore')}>
              <Link href="/discover?mode=map"><span aria-hidden="true">🗺️</span>{t('homeMore.map')}</Link>
              <Link href="/list-event"><span aria-hidden="true">🎪</span>{t('homeMore.listEvent')}</Link>
            </nav>
          </div>
        )}
      </main>
      {/* Not while a newcomer is choosing interests: one job at a time. */}
      {loaded && !(noInterests && tileCircles.length === 0) && (<button type="button" onClick={() => setMake('choose')} className={`fab fab--extended${compactFab || all.length > 0 ? ' fab--compact' : ''}`} aria-label={t('home.makeSomething')}>
        <span className="fab__plus" aria-hidden="true">+</span>
        <span className="fab__label">{t('home.makeSomething')}</span>
      </button>)}
      {make && <MakeSheet key={make} circles={tileCircles} start={make === 'post' && tileCircles.length > 1 ? 'post' : 'choose'} onClose={() => setMake(null)} />}
    </>
  );
}
