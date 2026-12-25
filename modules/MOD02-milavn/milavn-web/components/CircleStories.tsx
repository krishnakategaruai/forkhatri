'use client';

/* What is new in the member's circles, as a row of round photographs (owner, 25 Dec 2026: "like Insta stories").
 * A coloured ring means something new; it turns grey once seen. A tap brings the circle up over Home (CirclePanel). */

import { useMemo, useState } from 'react';
import { createPortal } from 'react-dom';
import { useTranslation } from 'react-i18next';

import CirclePanel from '@/components/CirclePanel';
import Photo from '@/components/Photo';
import type { Card, Circle, Post } from '@/lib/api';
import { initials } from '@/lib/format';
import { circlePhoto } from '@/lib/photos';
import { markSeen, readSeen, type Seen } from '@/lib/seen';

export type HomePost = Post & { circle_id: string };
type Story = { circle: Circle; posts: HomePost[]; plans: Card[] };

const newPost = (p: HomePost, seen: Seen) => !p.mine && Date.parse(p.created_at) > Date.parse(seen[p.circle_id] ?? '1970-01-01');
const newPlan = (c: Card, seen: Seen) => !c.viewer_status && !seen[`plan:${c.id}`];
const hasNew = (s: Story, seen: Seen) => s.posts.some((p) => newPost(p, seen)) || s.plans.some((c) => newPlan(c, seen));
const latest = (s: Story) => Math.max(0, ...s.posts.map((p) => Date.parse(p.created_at)));

export default function CircleStories({ posts, plans, reactions, circles, me, myPhoto, myName, onWrite }: {
  posts: HomePost[]; plans: Card[]; reactions: string[]; circles: Circle[]; me: string; myPhoto: string | null; myName: string; onWrite: () => void;
}) {
  const { t } = useTranslation();
  const [seen, setSeen] = useState(() => readSeen(me));
  const [was] = useState(seen); // as it was on arrival: the row is ordered by this, so looking at one does not shuffle it
  const [open, setOpen] = useState<{ id: string; since: string | null } | null>(null);
  // New ones first, then the most recent.
  const stories = useMemo(() => {
    const list: Story[] = circles.map((circle) => ({
      circle,
      posts: posts.filter((p) => p.circle_id === circle.id),
      plans: [...new Map(plans.filter((c) => c.circle_id === circle.id && c.status !== 'cancelled').map((c) => [c.id, c])).values()].sort((a, b) => Date.parse(a.time_start) - Date.parse(b.time_start)),
    }));
    return list.sort((a, b) => Number(hasNew(b, was)) - Number(hasNew(a, was)) || latest(b) - latest(a));
  }, [posts, plans, circles, was]);
  const at = stories.findIndex((s) => s.circle.id === open?.id);

  const show = (s: Story) => {
    setOpen({ id: s.circle.id, since: readSeen(me)[s.circle.id] ?? null }); // what was unread a moment ago still says "New" inside
    const now = new Date().toISOString();
    const marks = Object.fromEntries(s.plans.map((c) => [`plan:${c.id}`, now]));
    if (s.posts.length > 0) marks[s.circle.id] = new Date(latest(s)).toISOString();
    setSeen(markSeen(me, marks));
  };

  return (
    <div className="sto" role="group" aria-label={t('stories.label')}>
      <button type="button" className="sto__b" onClick={onWrite}>
        <span className="sto__ring sto__ring--me"><span className="sto__pic">{myPhoto ? <img src={myPhoto} alt="" /> : <i>{initials(myName)}</i>}</span><span className="sto__plus" aria-hidden="true">+</span></span>
        <span className="sto__name">{t('stories.yours')}</span>
      </button>
      {stories.map((s) => {
        const fresh = hasNew(s, seen);
        return (
          <button key={s.circle.id} type="button" className="sto__b" aria-haspopup="dialog" aria-label={t(fresh ? 'stories.openNew' : 'stories.open', { name: s.circle.name })} onClick={() => show(s)}>
            <span className="sto__ring" data-new={fresh || undefined}><span className="sto__pic"><Photo src={circlePhoto(s.circle)} sizes="80px" /></span></span>
            <span className="sto__name">{s.circle.name}</span>
          </button>
        );
      })}
      {open && at >= 0 && createPortal(
        <CirclePanel key={stories[at].circle.id} circle={stories[at].circle} plans={stories[at].plans} first={stories[at].posts} since={open.since} reactions={reactions} me={me}
          next={stories[at + 1]?.circle.name ?? null} onStep={(step) => { const to = stories[at + step]; if (to) show(to); }} onClose={() => setOpen(null)} />,
        document.body,
      )}
    </div>
  );
}
