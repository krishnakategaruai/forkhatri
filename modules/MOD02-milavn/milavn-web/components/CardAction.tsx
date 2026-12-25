'use client';

/* What a member can do with an event straight from its card: join a free one, book a paid one, or read that it is sold
 * out. Anything that needs more (a price to pay, a question to answer, a refusal) opens the event page. */

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import JoinBurst from '@/components/JoinBurst';
import { api, type Card } from '@/lib/api';
import { formatInr } from '@/lib/format';
import { useIdentity } from '@/lib/identity';

const over = (c: Card) => (c.time_end ? Date.parse(c.time_end) : Date.parse(c.time_start) + 2 * 3600_000) < Date.now();

export default function CardAction({ card }: { card: Card }) {
  const { t } = useTranslation();
  const { identity } = useIdentity();
  const router = useRouter();
  const [status, setStatus] = useState<string | null>(null);
  const mine = card.viewer_status && card.viewer_status !== 'cancelled' && card.viewer_status !== 'interested' ? card.viewer_status : null;
  const page = `/a/${card.slug}`;
  if (card.status === 'cancelled' || over(card)) return null;
  if ((card.batches?.length ?? 0) > 1 && !mine) return <Link href={page} className="bk">{t('classes.chooseTime')}</Link>;
  if (identity && card.host_member_id === identity.member_id && !card.listed_by) return <span className="pcd__you">{t('evp.youreHosting')}</span>;
  if (mine) return <span className="pcd__you">✓ {t(`card.youAre.${mine}`)}</span>;
  if (card.listed_by) return <Link href={page} className="bk">{t('book.see')}</Link>;
  if (card.spots_left === 0) return <Link href={page} className="bk bk--full">{t(card.price_paise != null ? 'book.soldOut' : 'card.full')}</Link>;
  if (card.price_paise != null) return <Link href={page} className="bk">{t('book.book')}</Link>;
  const join = async () => {
    try {
      const r = await api<{ status: string }>(`/occurrences/${card.id}/participation`, { body: { status: 'going' }, idempotent: true });
      if (r.status === 'cancelled') { router.push(page); return false; }
      setStatus(r.status);
      return r.status === 'going';
    } catch { router.push(page); return false; }
  };
  return <JoinBurst label={t('circles.join')} doneLabel={t(`card.youAre.${status ?? 'going'}`)} done={!!status} onJoin={join} />;
}

/** The price, and how many places are left once that is worth knowing (five, or a fifth of them). Never guessed. */
export function CardPrice({ card }: { card: Card }) {
  const { t, i18n } = useTranslation();
  const left = card.spots_left;
  const few = left !== null && left > 0 && card.capacity !== null && card.status !== 'cancelled' && !over(card) && left <= Math.max(5, Math.floor(card.capacity / 5));
  return (
    <span className="prc">
      <b>{card.listed_by ? (card.price_note || t('evp.free')) : card.price_paise != null ? formatInr(card.price_paise, i18n.language) : t('evp.free')}</b>
      {few ? <span className="prc__few">{t('book.few', { count: left })}</span> : card.going_count > 0 && <span key={card.going_count} className="pcard__count">{t('card.going', { count: card.going_count })}</span>}
    </span>
  );
}
