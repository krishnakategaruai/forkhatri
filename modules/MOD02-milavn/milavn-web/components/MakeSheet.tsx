'use client';

/* The one "+" of Milavn: write to a circle, plan an event, or start a circle. Writing asks which circle
 * (skipped when there is only one) and opens that circle with its writing box ready. */

import { useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { Glyph } from '@/components/Icons';
import CircleCover from '@/components/CircleCover';
import { Sheet } from '@/components/Sheet';
import { api, type Circle } from '@/lib/api';

export default function MakeSheet({ circles: given, start = 'choose', onClose }: { circles?: Circle[]; start?: 'choose' | 'post'; onClose: () => void }) {
  const { t } = useTranslation();
  const router = useRouter();
  const [step, setStep] = useState(start);
  const [fetched, setFetched] = useState<Circle[]>([]);
  useEffect(() => { if (!given) api<Circle[]>('/circles/mine').then(setFetched).catch(() => undefined); }, [given]);
  const circles = given ?? fetched;
  // Every choice leaves this page or closes the sheet, wherever it was opened from.
  const go = (href: string) => { onClose(); router.push(href); };
  const write = (id: string) => go(`/circles/${id}?write=1`);
  const label = t(step === 'post' ? 'make.whichCircle' : 'make.title');
  const choices = [
    ...(circles.length > 0 ? [{ k: 'post', emo: '✏️', go: () => (circles.length === 1 ? write(circles[0].id) : setStep('post')) }] : []),
    { k: 'plan', emo: '📅', go: () => go('/create') },
    { k: 'class', emo: '🎓', go: () => go('/classes/new') },
    { k: 'circle', emo: '👥', go: () => go('/circles?create=1') },
  ];
  return (
    <Sheet open onClose={onClose} label={label}>
      <div className="stack" style={{ gap: 16 }}>
        <h2 className="h2" style={{ margin: 0 }}>{label}</h2>
        {step === 'choose' ? choices.map((c) => (
          <button key={c.k} type="button" className="mkc" onClick={c.go}>
            <span className="mkc__emo" aria-hidden="true"><Glyph e={c.emo} size={26} /></span>
            <span><b>{t(`make.${c.k}`)}</b><small>{t(`make.${c.k}Hint`)}</small></span>
          </button>
        )) : circles.map((c) => (
          <button key={c.id} type="button" className="mkc" onClick={() => write(c.id)}>
            <span className="mkc__cover"><CircleCover variant="tile" name={c.name} coverUrl={c.cover_url} /></span>
            <span><b>{c.name}</b><small>{t('chapter.members', { count: c.member_count })}</small></span>
          </button>
        ))}
      </div>
    </Sheet>
  );
}
