'use client';

/* "From your circles" on Home: what the member's own people wrote, newest first. Three show, the rest open
 * in place, and then it ends ("You're all caught up"). React here; replying happens in the circle. */

import Link from 'next/link';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import Print from '@/components/Print';
import { api, resolveMediaUrl, type Circle } from '@/lib/api';
import { formatRelative, initials } from '@/lib/format';

export type HomePost = {
  id: string; circle_id: string; member_id: string; display_name: string; avatar: string | null; body: string; created_at: string; mine: boolean;
  photos: string[]; docs: { url: string; name: string }[]; is_announcement: boolean; reactions: Record<string, string[]>; comments: unknown[];
};
const FIRST = 3;

export default function HomePosts({ posts: loaded, reactions, circles, me, myPhoto, onWrite }: {
  posts: HomePost[]; reactions: string[]; circles: Circle[]; me: string; myPhoto: string | null; onWrite: () => void;
}) {
  const { t, i18n } = useTranslation();
  const [mine, setMine] = useState<Record<string, Record<string, string[]>>>({});
  const [picking, setPicking] = useState<string | null>(null);
  const [all, setAll] = useState(false);
  const nameOf = (id: string) => circles.find((c) => c.id === id)?.name ?? '';
  const shown = all ? loaded : loaded.slice(0, FIRST);

  const react = async (p: HomePost, emoji: string) => {
    setPicking(null);
    const before = mine[p.id] ?? p.reactions;
    const who = before[emoji] ?? [];
    setMine((m) => ({ ...m, [p.id]: { ...before, [emoji]: who.includes(me) ? who.filter((x) => x !== me) : [...who, me] } }));
    try { await api(`/circles/${p.circle_id}/posts/${p.id}/reactions`, { body: { emoji } }); } catch { setMine((m) => ({ ...m, [p.id]: before })); }
  };

  return (
    <section className="hp" aria-labelledby="hp-title">
      <h2 id="hp-title" className="hm-h">{t('homePosts.title')}</h2>
      <button type="button" className="hp__write" onClick={onWrite}>
        {myPhoto ? <img className="avatar" src={myPhoto} alt="" /> : <span className="avatar" />}
        <span>{t('homePosts.write')}</span><span aria-hidden="true">✏️</span>
      </button>
      {shown.map((p) => {
        const href = `/circles/${p.circle_id}#post-${p.id}`;
        const rx = mine[p.id] ?? p.reactions;
        const used = Object.entries(rx).filter(([, who]) => who.length > 0);
        const photo = resolveMediaUrl(p.photos[0]);
        return (
          <article key={p.id} className="hpost fade-in">
            <span className="hpost__hem" aria-hidden="true"><Print seed={p.circle_id} scale={0.45} /></span>
            {p.is_announcement && <span className="hpost__ann">📣 {t('homePosts.announcement')}</span>}
            <header className="hpost__head">
              <Link href={p.mine ? '/me' : `/p/${p.member_id}`} aria-label={p.display_name}>{p.avatar ? <img className="avatar avatar--lg" src={resolveMediaUrl(p.avatar) ?? ''} alt="" /> : <span className="avatar avatar--lg avatar--group">{initials(p.display_name)}</span>}</Link>
              <span className="grow" style={{ minWidth: 0 }}>
                <b className="truncate" style={{ display: 'block' }}>{p.mine ? t('circles.boardYou') : p.display_name}</b>
                <span className="caption truncate" style={{ display: 'block' }}><Link href={`/circles/${p.circle_id}`} className="hpost__circle">{nameOf(p.circle_id)}</Link> · {formatRelative(p.created_at, i18n.language)}</span>
              </span>
            </header>
            <Link href={href} className="hpost__main">
              {p.body && <p>{p.body}</p>}
              {photo && <span className="hpost__pic"><img src={photo} alt="" loading="lazy" onError={(e) => { (e.currentTarget.parentElement as HTMLElement).hidden = true; }} />{p.photos.length > 1 && <i>+{p.photos.length - 1}</i>}</span>}
              {p.docs.length > 0 && <span className="caption">📎 {p.docs[0].name}</span>}
            </Link>
            <footer className="hpost__acts">
              {used.map(([emoji, who]) => <button key={emoji} type="button" className="rxn" aria-pressed={who.includes(me)} aria-label={t('posts.reactWith', { emoji, count: who.length })} onClick={() => react(p, emoji)}>{emoji} {who.length}</button>)}
              <button type="button" className="rxn" aria-expanded={picking === p.id} aria-label={t('posts.react')} onClick={() => setPicking(picking === p.id ? null : p.id)}>🙂 +</button>
              {!p.is_announcement && <Link href={href} className="rxn hpost__reply">💬 {p.comments.length > 0 ? t('homePosts.replies', { count: p.comments.length }) : t('posts.reply')}</Link>}
              {picking === p.id && <span className="hpost__pick" role="group" aria-label={t('posts.react')}>{reactions.map((e) => <button key={e} type="button" aria-label={e} onClick={() => react(p, e)}>{e}</button>)}</span>}
            </footer>
          </article>
        );
      })}
      {!all && loaded.length > FIRST && <button type="button" className="btn btn--secondary" onClick={() => setAll(true)}>{t('homePosts.more', { count: loaded.length - FIRST })}</button>}
      {loaded.length > 0 && (all || loaded.length <= FIRST) && <p className="hp__end">✓ {t('homePosts.caughtUp')}</p>}
    </section>
  );
}
