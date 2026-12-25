'use client';

/* A circle brought up over Home (owner, 25 Dec 2026): its photograph, its coming plans and all its posts, newest
 * first, with what is new marked. React, reply and write here; the button on the photograph opens the circle itself.
 * Closing returns to the same place on Home. On a phone it rises from the bottom; on a wide screen it is a side panel. */

import Link from 'next/link';
import { useCallback, useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { Glyph, Send, X } from '@/components/Icons';
import Photo from '@/components/Photo';
import { api, ApiError, resolveMediaUrl, type Card, type Circle, type Post } from '@/lib/api';
import { formatRelative, formatWhen, initials } from '@/lib/format';
import { circlePhoto } from '@/lib/photos';
import { markSeen } from '@/lib/seen';

const newestFirst = (list: Post[]) => [...list].sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at));
const COMMENTS = 2; // the newest few; the rest open in place

export default function CirclePanel({ circle, plans, first, since, reactions, me, next, onStep, onClose }: {
  circle: Circle; plans: Card[]; first: Post[]; since: string | null; reactions: string[]; me: string; next: string | null; onStep: (step: 1 | -1) => void; onClose: () => void;
}) {
  const { t, i18n } = useTranslation();
  const box = useRef<HTMLDialogElement>(null);
  const [posts, setPosts] = useState(() => newestFirst(first)); // Home already has the newest few, so there is no empty wait
  const [draft, setDraft] = useState('');
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const touch = useRef<{ x: number; y: number; top: boolean } | null>(null);

  const load = useCallback(() => api<{ posts: Post[] }>(`/circles/${circle.id}/posts`).then((r) => {
    const all = newestFirst(r.posts);
    setPosts(all);
    if (all[0]) markSeen(me, { [circle.id]: all[0].created_at });
  }), [circle.id, me]);
  useEffect(() => { load().catch(() => setNote(t('state.error'))); }, [load, t]);
  useEffect(() => {
    const d = box.current;
    if (d && !d.open) d.showModal();
    document.documentElement.style.overflow = 'hidden';
    return () => { document.documentElement.style.overflow = ''; };
  }, []);

  const write = async (path: string, body: string) => {
    setBusy(true); setNote(null);
    try { await api(path, { body: { body } }); await load(); return true; } catch (e) { setNote(e instanceof ApiError ? e.message : t('state.error')); return false; } finally { setBusy(false); }
  };
  const react = async (p: Post, emoji: string) => {
    const set = (r: Record<string, string[]>) => setPosts((all) => all.map((x) => (x.id === p.id ? { ...x, reactions: r } : x)));
    const before = p.reactions ?? {};
    const who = before[emoji] ?? [];
    set({ ...before, [emoji]: who.includes(me) ? who.filter((x) => x !== me) : [...who, me] });
    try { await api(`/circles/${circle.id}/posts/${p.id}/reactions`, { body: { emoji } }); } catch { set(before); }
  };
  const isNew = (p: Post) => !p.mine && Date.parse(p.created_at) > Date.parse(since ?? '1970-01-01');

  return (
    <dialog ref={box} className="cpn" aria-label={circle.name} onCancel={(e) => { e.preventDefault(); onClose(); }} onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}
      onTouchStart={(e) => { const sideways = (e.target as Element).closest('.cpn__plans'); touch.current = sideways ? null : { x: e.touches[0].clientX, y: e.touches[0].clientY, top: (box.current?.querySelector('.cpn__in')?.scrollTop ?? 0) <= 0 }; }}
      onTouchEnd={(e) => {
        const from = touch.current; if (!from) return;
        const dx = e.changedTouches[0].clientX - from.x; const dy = e.changedTouches[0].clientY - from.y;
        if (from.top && dy > 110 && dy > Math.abs(dx) * 1.5) onClose(); else if (Math.abs(dx) > 70 && Math.abs(dx) > Math.abs(dy) * 2) onStep(dx < 0 ? 1 : -1);
      }}>
      <div className="cpn__in">
        <header className="cpn__top">
          <Photo src={circlePhoto(circle)} sizes="(min-width: 900px) 520px, 100vw" eager />
          <button type="button" className="cpn__x" aria-label={t('common.close')} onClick={onClose}><X size={22} /></button>
          <div className="cpn__name"><h2>{circle.name}</h2><Link href={`/circles/${circle.id}`} className="cpn__open">{t('stories.openCircle')}</Link></div>
        </header>
        {plans.length > 0 && (
          <section aria-label={t('stories.coming')}>
            <h3>{t('stories.coming')}</h3>
            <div className="cpn__plans">
              {plans.map((c) => (
                <Link key={c.id} href={`/a/${c.slug}`} className="cpn__plan">
                  <span className="cpn__ppic"><Photo src={c.cover_image_url} sizes="88px" /></span>
                  <span><b>{c.title}</b><small>{formatWhen(c.time_start, i18n.language)}</small>{c.viewer_status && c.viewer_status !== 'cancelled' && <small>✓ {t(`card.youAre.${c.viewer_status}`)}</small>}</span>
                </Link>
              ))}
            </div>
          </section>
        )}
        <section aria-label={t('posts.title')}>
          <h3>{t('posts.title')}</h3>
          {posts.length === 0 && <p className="cpn__none">{t('stories.none')}</p>}
          {posts.map((p) => <PanelPost key={p.id} post={p} fresh={isNew(p)} me={me} reactions={reactions} busy={busy} onReact={(e) => void react(p, e)} onReply={(body) => write(`/circles/${circle.id}/posts/${p.id}/comments`, body)} />)}
          {next && <button type="button" className="cpn__next" onClick={() => onStep(1)}>{t('stories.nextCircle', { name: next })} ›</button>}
        </section>
      </div>
      {note && <p className="cpn__note" role="alert">{note}</p>}
      <form className="cpn__write" onSubmit={async (e) => { e.preventDefault(); if (draft.trim() && !busy && await write(`/circles/${circle.id}/posts`, draft.trim())) { setDraft(''); box.current?.querySelector('.cpn__in')?.scrollTo({ top: 0 }); } }}>
        <input value={draft} maxLength={1000} onChange={(e) => setDraft(e.target.value)} placeholder={t('stories.write')} aria-label={t('stories.write')} />
        {draft.trim() && <button type="submit" aria-label={t('posts.post')} disabled={busy}><Send size={20} on /></button>}
      </form>
    </dialog>
  );
}

function PanelPost({ post: p, fresh, me, reactions, busy, onReact, onReply }: {
  post: Post; fresh: boolean; me: string; reactions: string[]; busy: boolean; onReact: (emoji: string) => void; onReply: (body: string) => Promise<boolean>;
}) {
  const { t, i18n } = useTranslation();
  const [picking, setPicking] = useState(false);
  const [reply, setReply] = useState<string | null>(null);
  const [all, setAll] = useState(false);
  const used = Object.entries(p.reactions ?? {}).filter(([, who]) => who.length > 0);
  const comments = p.comments ?? [];
  const shown = all ? comments : comments.slice(-COMMENTS);
  const photos = (p.photos ?? []).map((x) => resolveMediaUrl(x)).filter((x): x is string => Boolean(x));
  const face = (who: { avatar: string | null; display_name: string }) => (who.avatar ? <img loading="lazy" decoding="async" className="avatar" src={resolveMediaUrl(who.avatar) ?? ''} alt="" /> : <span className="avatar avatar--none" aria-hidden="true">{initials(who.display_name)}</span>);
  return (
    <article className="cpo">
      {p.is_announcement && <span className="cpo__ann"><Glyph e="📣" /> {t('posts.announcement')}</span>}
      <header>{face(p)}<b>{p.mine ? t('circles.boardYou') : p.display_name}</b><small>{formatRelative(p.created_at, i18n.language)}</small>{fresh && <span className="cpo__new">{t('stories.new')}</span>}</header>
      {p.body && <p>{p.body}</p>}
      {photos.length > 0 && <div className="cpo__pics" data-many={photos.length > 1 || undefined}>{photos.map((src) => <img key={src} src={src} alt="" loading="lazy" onError={(e) => { e.currentTarget.hidden = true; }} />)}</div>}
      {(p.docs ?? []).map((d) => <a key={d.url} className="cpo__doc" href={resolveMediaUrl(d.url) ?? '#'} target="_blank" rel="noreferrer"><Glyph e="📎" /> {d.name}</a>)}
      <footer>
        {used.map(([e, who]) => <button key={e} type="button" className="cpo__rx" aria-pressed={who.includes(me)} aria-label={t('posts.reactWith', { emoji: e, count: who.length })} onClick={() => onReact(e)}>{e} {who.length}</button>)}
        {picking ? reactions.map((e) => <button key={e} type="button" className="cpo__pick" aria-label={e} onClick={() => { setPicking(false); onReact(e); }}>{e}</button>) : <button type="button" className="cpo__act" onClick={() => setPicking(true)}><Glyph e="😊" /> {t('posts.react')}</button>}
        {!picking && !p.is_announcement && <button type="button" className="cpo__act" aria-expanded={reply !== null} onClick={() => setReply(reply === null ? '' : null)}><Glyph e="💬" /> {t('posts.reply')}</button>}
      </footer>
      {comments.length > shown.length && <button type="button" className="cpo__act" onClick={() => setAll(true)}>{t('stories.allReplies', { count: comments.length })}</button>}
      {shown.length > 0 && <ul>{shown.map((c) => <li key={c.id}>{face(c)}<span><b>{c.mine ? t('circles.boardYou') : c.display_name}</b> {c.body}</span></li>)}</ul>}
      {reply !== null && (
        <form className="cpn__write" onSubmit={async (e) => { e.preventDefault(); if (reply.trim() && !busy && await onReply(reply.trim())) setReply(null); }}>
          <input autoFocus value={reply} maxLength={500} onChange={(e) => setReply(e.target.value)} placeholder={t('posts.commentPlaceholder')} aria-label={t('posts.addComment')} />
          {reply.trim() && <button type="submit" aria-label={t('posts.reply')} disabled={busy}><Send size={20} on /></button>}
        </form>
      )}
    </article>
  );
}
