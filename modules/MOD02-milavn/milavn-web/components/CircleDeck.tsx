'use client';

/* The member's circles as photographs in one deck, then circles they may like with Join on the card. Joining an
 * "ask first" circle sends a request and says so; a women-only circle opens its own page (one-time question). */

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import Deck from '@/components/Deck';
import JoinBurst from '@/components/JoinBurst';
import Photo from '@/components/Photo';
import { api, ApiError, type Card, type Circle } from '@/lib/api';
import { formatWhen } from '@/lib/format';
import { circlePhoto } from '@/lib/photos';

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
    const facts = [c.women_only ? t('group.womenOnly') : null, c.member_count > 0 ? t('chapter.members', { count: c.member_count }) : t('findPeople.new'), isMine ? null : c.locality_label].filter(Boolean).join(', ');
    return (
      <article key={c.id} className="ccd" data-circle={isMine ? 'mine' : 'other'}>
        <Link href={`/circles/${c.id}`} className="ccd__link">
          <span className="ccd__pic"><Photo src={circlePhoto(c)} sizes="(min-width: 900px) 340px, 78vw" /></span>
          <b className="ccd__name">{c.name}</b>
          <span className="ccd__line">{plan ? `${plan.title}, ${formatWhen(plan.time_start, i18n.language)}` : facts}</span>
        </Link>
        {!isMine && (state[c.id] === 'asked' ? <span className="ccd__asked">{t('homeMore.requested')}</span>
          : <JoinBurst label={t('circles.join')} doneLabel={t('circles.joined')} done={state[c.id] === 'joined'} onJoin={() => join(c)} />)}
      </article>
    );
  };
  return (
    <>
      <Deck label={label} className="deck--circles">
        {mine.map((c) => card(c, true))}
        {others.map((c) => card(c, false))}
        <Link href="/circles?create=1" className="ccd ccd--new"><span className="ccd__pic"><Photo src="/assets/covers/meet.jpg" sizes="78vw" /></span><b className="ccd__name">{t('findPeople.start')}</b><span className="ccd__line">{t('make.circleHint')}</span></Link>
      </Deck>
      {note && <p className="caption" role="status" style={{ margin: 0 }}>{note}</p>}
    </>
  );
}
