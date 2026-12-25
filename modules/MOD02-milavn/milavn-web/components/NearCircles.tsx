'use client';

/* Circles near the member that they are not in yet, as a two-across grid of cards with a Join button
 * (Communitie-style clubs grid, in Milavn's colours). Joining happens right here; an "ask first" circle
 * sends a request and says so; a women-only circle opens its own page, which has its one-time question. */

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import JoinBurst from '@/components/JoinBurst';
import { api, ApiError, resolveMediaUrl, type Circle } from '@/lib/api';
import { circleEmoji } from '@/lib/circle-emoji';
import { initials } from '@/lib/format';

export default function NearCircles({ circles, title, seeAll, onJoined }: { circles: Circle[]; title: string; seeAll: string; onJoined?: () => void }) {
  const { t } = useTranslation();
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
      if (!asked && onJoined) setTimeout(onJoined, 1400); // after the little celebration
      return !asked;
    } catch (e) { setNote(e instanceof ApiError ? e.message : t('state.error')); return false; }
  };

  return (
    <section className="stack fade-in" style={{ gap: 10 }}>
      <div className="row row--between"><h2 className="hm-h">{title}</h2><Link href="/circles" className="link caption">{seeAll} ›</Link></div>
      <div className="ncg">
        {circles.map((c) => {
          const cover = resolveMediaUrl(c.cover_url ?? null);
          const emo = circleEmoji(c);
          const s = state[c.id];
          return (
            <div key={c.id} className="ncg__card">
              <Link href={`/circles/${c.id}`} className="ncg__link">
                <span className="ncg__top">
                  <span className="ncg__pic" aria-hidden="true">{cover ? <img src={cover} alt="" loading="lazy" /> : emo ?? initials(c.name)}</span>
                  <span className="ncg__kind">{c.kind_label || c.type_label}</span>
                </span>
                <b className="ncg__name">{c.name}</b>
                <span className="ncg__line">{[c.locality_label, c.women_only ? t('group.womenOnly') : null].filter(Boolean).join(' · ')}</span>
                <span className="ncg__line">👥 {t('chapter.members', { count: c.member_count })}</span>
              </Link>
              {s === 'asked'
                ? <span className="ncg__asked">⏳ {t('homeMore.requested')}</span>
                : <JoinBurst wide label={t('circles.join')} doneLabel={t('circles.joined')} done={s === 'joined'} onJoin={() => join(c)} />}
            </div>
          );
        })}
      </div>
      {note && <p className="caption" role="status" style={{ margin: 0 }}>{note}</p>}
    </section>
  );
}
