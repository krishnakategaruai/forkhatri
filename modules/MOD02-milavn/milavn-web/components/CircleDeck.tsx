'use client';

/* The member's circles as cloth cards in one deck, then circles they may like with Join on the card. Joining an
 * "ask first" circle sends a request and says so; a women-only circle opens its own page (one-time question). */

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import Deck from '@/components/Deck';
import JoinBurst from '@/components/JoinBurst';
import Print, { Medal } from '@/components/Print';
import { api, ApiError, resolveMediaUrl, type Card, type Circle } from '@/lib/api';
import { artOf, dyeVars } from '@/lib/art';
import { circleEmoji } from '@/lib/circle-emoji';
import { formatWhen } from '@/lib/format';

export default function CircleDeck({ mine, others, next, label, onJoined }: { mine: Circle[]; others: Circle[]; next: (id: string) => Card | undefined; label: string; onJoined: () => void }) {
  const { t, i18n } = useTranslation();
  const router = useRouter();
  const [state, setState] = useState<Record<string, 'joined' | 'asked'>>({});
  const [note, setNote] = useState<string | null>(null);
  const join = async (c: Circle) => {
    if (c.women_only) { router.push(`/circles/${c.id}`); return false; }
    try {
      const r = await api<{ status: string }>(`/circles/${c.id}/join`, { body: {} });
      const asked = r.status === 'pending';
      setState((s) => ({ ...s, [c.id]: asked ? 'asked' : 'joined' }));
      setNote(asked ? t('join.asked') : null);
      if (!asked) setTimeout(onJoined, 1400); // after the little celebration
      return !asked;
    } catch (e) { setNote(e instanceof ApiError ? e.message : t('state.error')); return false; }
  };
  const card = (c: Circle, isMine: boolean) => {
    const plan = next(c.id);
    const photo = resolveMediaUrl(c.cover_url);
    const kind = c.kind_label || (c.circle_type === 'interest' ? null : c.type_label);
    return (
      <article key={c.id} className="ccd" data-circle={isMine ? 'mine' : 'other'} style={dyeVars(artOf(c.id).dye)}>
        <Link href={`/circles/${c.id}`} className="ccd__link">
          <span className="ccd__cloth">{photo ? <img src={photo} alt="" loading="lazy" /> : <Print seed={c.id} />}{(kind || c.women_only) && <span className="ccd__kind">{c.women_only ? t('group.womenOnly') : kind}</span>}</span>
          <span className="ccd__medal"><Medal emoji={circleEmoji(c) ?? '🤝'} /></span>
          <b className="ccd__name">{c.name}</b>
          {c.description && <span className="ccd__desc">{c.description}</span>}
          <span className="ccd__who">
            {(c.faces ?? []).filter((f) => f.avatar).slice(0, 4).map((f) => <img key={f.member_id} src={resolveMediaUrl(f.avatar) ?? ''} alt="" />)}
            <span>{[c.member_count > 0 ? t('chapter.members', { count: c.member_count }) : t('findPeople.new'), !isMine && c.locality_label].filter(Boolean).join(', ')}</span>
          </span>
        </Link>
        {plan && <Link href={`/a/${plan.slug}`} className="ccd__next"><span aria-hidden="true">📅</span><span className="truncate"><b>{plan.title}</b> · {formatWhen(plan.time_start, i18n.language)}</span><span aria-hidden="true">→</span></Link>}
        <div className="ccd__act">
          {isMine ? <Link href={`/circles/${c.id}`} className="ccd__open">{t('poster.open')}</Link>
            : state[c.id] === 'asked' ? <span className="ccd__asked">⏳ {t('homeMore.requested')}</span>
              : <JoinBurst wide label={t('circles.join')} doneLabel={t('circles.joined')} done={state[c.id] === 'joined'} onJoin={() => join(c)} />}
        </div>
      </article>
    );
  };
  return (
    <>
      <Deck label={label} className="deck--circles">
        {mine.map((c) => card(c, true))}
        {others.map((c) => card(c, false))}
        <Link href="/circles?create=1" className="ccd ccd--new"><span aria-hidden="true">+</span><b>{t('findPeople.start')}</b><small>{t('make.circleHint')}</small></Link>
      </Deck>
      {note && <p className="caption" role="status" style={{ margin: 0 }}>{note}</p>}
    </>
  );
}
