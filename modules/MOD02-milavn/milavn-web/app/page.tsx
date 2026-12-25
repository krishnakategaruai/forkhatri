'use client';

/* Home (FR004, FR006-FR008, FR038 · UX04 · UI04).
 * [25 Dec 2026, owner: "people connect to Milavn, and its simpleness"] Milavn is a community app, so Home is
 * about the member's people, in one order that never changes:
 *   1. one photograph, the whole screen: my next plan, and a swipe to the next   2. my circles, and ones I may like
 *      (what they are saying is a row of ringed photographs above the stack, CircleStories.tsx)
 *   3. what's on near me   4. things to do together   5. an invitation to host.
 * The photograph is the design; everything else is words and space.
 * A quiet city still widens to nearby and online plans, each labelled (Q5 2026-10-06). */

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { Glyph } from '@/components/Icons';
import { TEMPLATES, TEMPLATE_FILL } from '@/lib/first-run';
import TopActions from '@/components/TopActions';
import { FORKHATRI_ENTRANCE_URL } from '@/lib/platform';
import CircleDeck from '@/components/CircleDeck';
import CircleStories, { type HomePost } from '@/components/CircleStories';
import HeroPager from '@/components/HeroPager';
import { useTaxonomy } from '@/components/InterestPicker';
import MakeSheet from '@/components/MakeSheet';
import JoinBurst from '@/components/JoinBurst';
import ExposToExplore from '@/components/ExposToExplore';
import Photo from '@/components/Photo';
import PhotoWall from '@/components/PhotoWall';
import PlanRail from '@/components/PlanRail';
import SlideTabs from '@/components/SlideTabs';
import { CardSkeleton, ErrorState } from '@/components/States';
import { api, ApiError, resolveMediaUrl, type AroundYou, type Card, type Circle, type Profile } from '@/lib/api';
import { formatTime, intlLocale } from '@/lib/format';
import { scheduleLine } from '@/lib/classes';
import { useIdentity } from '@/lib/identity';
import { GROUP_ICONS, interestLabel } from '@/lib/interests';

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
  const [pastHero, setPastHero] = useState(false);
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

  const memberKey = identity?.member_id ?? '';
  // Someone with no circle yet picks what they love from a row of chips; each tap is saved and re-deals the deck.
  const taxonomy = useTaxonomy();
  const picks = profile?.interests ?? [];
  const [pickNote, setPickNote] = useState<string | null>(null);
  const pickTurn = useRef(0);
  const togglePick = async (tag: string) => {
    if (!profile) return;
    const next = picks.includes(tag) ? picks.filter((x) => x !== tag) : [...picks, tag];
    setPickNote(null); setProfile({ ...profile, interests: next });
    const turn = (pickTurn.current += 1); // quick taps: only the newest answer counts
    try { const saved = await api<Profile>('/profile/interests', { method: 'PUT', body: { interests: next } }); if (turn === pickTurn.current) setProfile(saved); }
    catch (e) { if (turn === pickTurn.current) setProfile(profile); setPickNote(e instanceof ApiError ? e.message : t('state.error')); }
  };

  // "Groups near you": open groups in the member's city they are not in yet.
  const [nearGroups, setNearGroups] = useState<Circle[] | null>(null);
  // The member's own circles with their cover and faces, for the tiles (the feed only carries names).
  const [myCircles, setMyCircles] = useState<Circle[] | null>(null);
  const clearHere = () => { try { sessionStorage.removeItem('milavn.here'); } catch { /* ignore */ } setHere(null); };

  // "Make something happen" (thesis §71) is a principle, so the button says
  // so; it folds to "+" once the person is reading cards.
  useEffect(() => {
    const onScroll = () => { setCompactFab(window.scrollY > 160); setPastHero(window.scrollY > (document.querySelector<HTMLElement>('.opn')?.offsetHeight ?? 0) - 96); }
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
      .then((list) => setNearGroups(list.filter((c) => !c.viewer_role && (c.locality_city ?? '').toLowerCase() === homeCity).sort((a, b) => Number(likes(b)) - Number(likes(a))).slice(0, 8)))
      .catch(() => setNearGroups([]));
  }, [signedIn, homeCity, interests]);

  const [nowMs, setNowMs] = useState(() => Date.now());
  useEffect(() => { const id = setInterval(() => setNowMs(Date.now()), 60000); return () => clearInterval(id); }, []);

  // [060] Main events the Samaj reviewers picked count among what is on, even from outside the member's area.
  const [highlights, setHighlights] = useState<Card[]>([]);
  const [classes, setClasses] = useState<Card[]>([]);
  useEffect(() => { if (signedIn) api<{ near: Card[]; online: Card[] }>('/classes').then((r) => setClasses([...r.near, ...r.online].slice(0, 8))).catch(() => setClasses([])); }, [signedIn]);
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

  const nextOf = (id: string) => [...(hero ? [hero] : []), ...all].filter((c) => c.circle_id === id && c.status !== 'cancelled').sort((a, b) => Date.parse(a.time_start) - Date.parse(b.time_start))[0];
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
    <section className="stack fade-in" style={{ gap: 12 }}>
      <h2 className="hm-h">{t('homeMore.startOne')}</h2>
      <div className="hm-start">
        {TEMPLATES.map((k) => (
          <Link key={k} href={`/create?template=${k}`}>
            <Glyph e={TEMPLATE_FILL[k].icon} />{t(`homeMore.tpl.${k}`)}
          </Link>
        ))}
      </div>
    </section>
  );

  const placeName = data?.viewer_locality ?? '';
  const suggested = (nearGroups ?? []).filter((c) => !tileCircles.some((m) => m.id === c.id));
  const newcomer = loaded && tileCircles.length === 0;
  // The opening pages: my next plan, then main events and the soonest others.
  const stage = hero ? [hero, ...highlights.filter((c) => c.id !== hero.id), ...all.filter((c) => c.status !== 'cancelled' && !highlights.some((h) => h.id === c.id))].filter((c) => endOf(c) > nowMs).slice(0, 6) : [];
  const isMine = (c: Card) => c.host_member_id === memberKey || ['going', 'checked_in'].includes(c.viewer_status ?? '') || joined[c.id] === 'going';
  const whenOf = (iso: string) => {
    const ist = (ms: number) => Math.floor((ms + 19_800_000) / 86_400_000); // India has no clock changes
    const day = ist(Date.parse(iso)) - ist(nowMs);
    const d = day === 0 ? t('home.today') : day === 1 ? t('home.tomorrow') : new Intl.DateTimeFormat(intlLocale(i18n.language), { timeZone: 'Asia/Kolkata', ...(day < 7 ? { weekday: 'long' } : { day: 'numeric', month: 'long' }) }).format(new Date(iso));
    return `${d}, ${formatTime(iso, i18n.language)}`;
  };
  const say = (c: Card) => {
    const n = bumped(c).going_count;
    if (c.host_member_id === memberKey) return t('stage.hosting', { count: n });
    if (isMine(c)) return t(n > 1 ? 'stage.youAnd' : 'stage.you', { count: Math.max(1, n - 1) });
    if (c.spots_left === 0) return t('stage.full', { count: n });
    return n > 0 ? t('stage.room', { count: n }) : t('stage.first');
  };
  return (
    <div className="hmx" data-hero={stage.length > 0 && !pastHero ? '' : undefined} data-hashero={stage.length > 0 ? '' : undefined} data-moved={compactFab || undefined}>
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
              <Glyph e="📍" /> {locating ? t('home.locating') : here ? `${placeName} · ${t('home.hereNow')} ×` : placeName}
            </button>
          )}
        </div>
        <TopActions search people />
      </header>
      <main className="screen hm3">
        {hereFailed && data && <p className="caption" role="status" style={{ margin: 0 }}>{t('homeMore.hereFailed', { locality: placeName })}</p>}
        {error && <ErrorState onRetry={load} />}
        {!loaded && !error && <CardSkeleton count={2} />}

        {loaded && stage.length > 0 && (
          <HeroPager label={t('homeMore.showPlans')} slides={stage.map((c) => ({ card: bumped(c), label: c.id === hero?.id && heroIsPlan ? heroLabel : c.listed_by ? t('outside.label') : c.featured ? t('stage.main') : null, when: scheduleLine(c, i18n.language, t) ?? whenOf(c.time_start), who: say(c), action: joinAction(c) }))} />
        )}
        {loaded && stage.length === 0 && <><p className="hm-none" role="status">{t('homeMore.nothingYet', { locality: placeName })}</p>{startOne}</>}

        {loaded && (
          <section className="hsec hsec--split" aria-labelledby="ppl-title">
            <div className="hsec__side">
            <header className="hsec__head"><div><h2 id="ppl-title">{t(newcomer ? 'findPeople.title' : 'homeMore.yourPeople')}</h2><p>{t(newcomer ? 'findPeople.pick' : 'homeMore.yourPeopleSub')}</p></div><Link href="/circles" className="hsec__all">{t('homeMore.allCircles')}</Link></header>
            {!newcomer && <CircleStories posts={feed.posts} plans={[...(hero ? [hero] : []), ...all, ...further]} reactions={feed.reactions} circles={tileCircles} me={memberKey} myName={identity?.display_name ?? ''} myPhoto={resolveMediaUrl(profile?.photo_url ?? identity?.avatar ?? null)} onWrite={() => (tileCircles.length === 1 ? router.push(`/circles/${tileCircles[0].id}?write=1`) : setMake('post'))} />}
            {newcomer && taxonomy.length > 0 && (
              <div className="love" role="group" aria-label={t('findPeople.pick')}>
                {taxonomy.flatMap((g) => g.interests.slice(0, 2).map((x) => (
                  <button key={x.tag} type="button" aria-pressed={picks.includes(x.tag)} onClick={() => void togglePick(x.tag)}><Glyph e={GROUP_ICONS[g.key ?? g.group] ?? '✨'} />{interestLabel(t, x.tag, x.label)}</button>
                )))}
              </div>
            )}
            {pickNote && <p className="field__error" role="alert" style={{ margin: 0 }}>{pickNote}</p>}
            </div>
            <CircleDeck key={`${tileCircles.length}-${interests}`} mine={tileCircles} others={suggested} next={nextOf} label={t('homeMore.yourPeople')} onJoined={onJoined} />
          </section>
        )}

        {loaded && all.length > 0 && (
          <section className="hsec">
            <header className="hsec__head"><div><h2>{t('homeMore.whatsOn', { place: placeName })}</h2></div><Link href="/discover?mode=map" className="hsec__all">{t('homeMore.map')}</Link></header>
            <SlideTabs label={t('homeMore.showPlans')} items={filters.map((f) => ({ key: f, label: filterLabel[f] }))} value={filter} onChange={setFilter} />
            <div key={filter} className={`hm-list hm-list--${dir}`}>
              {shown.length === 0 && (
                <div className="row hm-empty" style={{ gap: 12, flexWrap: 'wrap', alignItems: 'center' }}>
                  <Glyph e="✨" size={28} />
                  <p className="caption" role="status" style={{ margin: 0 }}>{filter === 'today' ? t('homeMore.nothingToday') : filter === 'tomorrow' ? t('homeMore.nothingTomorrow') : filter === 'foryou' ? t('homeMore.nothingForYou') : t('homeMore.filterEmpty')}</p>
                  {nextFilled && <button type="button" className="link" onClick={() => setFilter(nextFilled.f)}>{filterLabel[nextFilled.f]} ({nextFilled.n}) ›</button>}
                </div>
              )}
              {shown.length > 0 && <PlanRail cards={shown.map(bumped)} action={joinAction} onEdge={stepFilter} />}
            </div>
          </section>
        )}

        {/* [Q5] A quiet Home widens; each card says where it is. */}
        {loaded && further.length > 0 && (
          <section className="hsec">
            <header className="hsec__head"><div><h2>{t('homeMore.further')}</h2></div></header>
            <PlanRail cards={further} action={joinAction} />
          </section>
        )}

        {loaded && classes.length > 0 && (
          <section className="hsec">
            <header className="hsec__head"><div><h2>{t('homeMore.classes')}</h2></div><Link href="/classes" className="hsec__all">{t('circles.all')}</Link></header>
            <PlanRail cards={classes} />
          </section>
        )}

        {/* [owner 2026-12-19] Expos: big fairs with many stalls; shows only while there is one. */}
        {loaded && <ExposToExplore />}
        {loaded && <PhotoWall plans={[...(hero ? [hero] : []), ...all, ...further]} circles={[...tileCircles, ...suggested]} />}
        {loaded && (
          <section className="hst">
            <span className="hst__pic"><Photo src="/assets/covers/kw-dinner.jpg" sizes="(min-width: 900px) 60vw, 100vw" /></span>
            <div className="hst__txt">
              <h2>{t('hostOne.title')}</h2>
              <p>{t('hostOne.line')}</p>
              <button type="button" className="hst__btn" onClick={() => setMake('choose')}>{t('home.makeSomething')}</button>
              <Link href="/list-event" className="hsec__all">{t('homeMore.listEvent')}</Link>
            </div>
          </section>
        )}
      </main>
      {loaded && (
        <button type="button" onClick={() => setMake('choose')} className={`fab fab--extended${compactFab || all.length > 0 ? ' fab--compact' : ''}`} aria-label={t('home.makeSomething')}>
          <span className="fab__plus" aria-hidden="true">+</span>
          <span className="fab__label">{t('home.makeSomething')}</span>
        </button>
      )}
      {make && <MakeSheet key={make} circles={tileCircles} start={make === 'post' && tileCircles.length > 1 ? 'post' : 'choose'} onClose={() => setMake(null)} />}
    </div>
  );
}
