'use client';

/* [057] "What is it about?" for events and circles: one searchable drop-down over the same list as the
 * member's interests, or their own words when nothing fits. Value: a tag, "other:<words>" or ''. */

import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { Glyph } from '@/components/Icons';
import { useTaxonomy } from '@/components/InterestPicker';
import { useIdentity } from '@/lib/identity';
import { GROUP_ICONS, OTHER_MAX_CHARS, OTHER_PREFIX, groupLabel, interestLabel } from '@/lib/interests';

export default function TopicPicker({ value, onChange, label }: { label?: string; value: string; onChange: (topic: string, category: string | null) => void }) {
  const { t } = useTranslation();
  const taxonomy = useTaxonomy();
  const { profile } = useIdentity();
  const [q, setQ] = useState('');
  const [open, setOpen] = useState(false);
  const needle = q.trim().toLowerCase();
  const all = taxonomy.flatMap((g) => g.interests);
  const mine = all.filter((i) => profile?.interests?.includes(i.tag));
  const matches = (tag: string, label: string, group: string) =>
    !needle || [interestLabel(t, tag, label), label, group].some((x) => x.toLowerCase().includes(needle));
  const groups = [
    ...(!needle && mine.length ? [{ key: 'mine', name: t('topic.yours'), items: mine }] : []),
    ...taxonomy.map((g) => ({ key: g.key ?? g.group, name: groupLabel(t, g), items: g.interests.filter((i) => matches(i.tag, i.label, groupLabel(t, g))) })),
  ].filter((g) => g.items.length > 0);
  const exact = all.some((i) => i.label.toLowerCase() === needle || interestLabel(t, i.tag, i.label).toLowerCase() === needle);
  const pick = (tag: string, category: string | null) => { onChange(tag, category); setQ(''); setOpen(false); };

  return (
    <div className="stack" style={{ gap: 6 }} onBlur={(e) => { if (!e.currentTarget.contains(e.relatedTarget)) setOpen(false); }}>
      <span className="field__label">{label ?? t('topic.label')}</span>
      {value ? (
        <div className="chips">
          <button type="button" className="chip chip--sm chip--on" aria-label={`${t('topic.remove')} ${interestLabel(t, value)}`} onClick={() => pick('', null)}>
            {interestLabel(t, value)} <span aria-hidden="true">✕</span>
          </button>
        </div>
      ) : (
        <input className="field__input" name="topic" value={q} maxLength={OTHER_MAX_CHARS} placeholder={t('topic.search')} aria-label={label ?? t('topic.label')} aria-expanded={open}
          onFocus={() => setOpen(true)} onChange={(e) => { setQ(e.target.value); setOpen(true); }} onKeyDown={(e) => { if (e.key === 'Escape') setOpen(false); }} />
      )}
      {open && !value && (
        <div className="card stack" style={{ maxHeight: 260, overflowY: 'auto', padding: 12, gap: 12 }}>
          {needle && !exact && (
            <button type="button" className="chip chip--sm" style={{ alignSelf: 'flex-start' }} onClick={() => pick(`${OTHER_PREFIX}${q.trim().replace(/\s+/g, ' ')}`, null)}>
              <Glyph e="➕" /> {t('topic.addOwn', { words: q.trim() })}
            </button>
          )}
          {groups.map((g) => (
            <div key={g.key} className="stack" style={{ gap: 6 }}>
              <span className="caption"><Glyph e={GROUP_ICONS[g.key] ?? '✨'} /> {g.name}</span>
              <div className="chips">
                {g.items.map((i) => (
                  <button key={i.tag} type="button" className="chip chip--sm" onClick={() => pick(i.tag, i.intent_category ?? null)}>{interestLabel(t, i.tag, i.label)}</button>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
