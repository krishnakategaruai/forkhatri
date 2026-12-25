/* Classes (app/classes): coaching, camps, workshops and courses. A course on set days carries a `schedule` from the
 * API; everything that says when it happens says it through here, in India time. */

import type { Card } from '@/lib/api';
import { formatTime, intlLocale } from '@/lib/format';

export type Schedule = { weekdays: number[]; from: string; to: string | null; classes: number; next_at: string | null; times: [string, string | null][] };
export type Batch = { slug: string; time_start: string; from: string; spots_left: number | null };

const MONDAY = Date.UTC(2027, 0, 4, 12); // a known Monday, to name weekdays
export const weekdayName = (n: number, lang: string, width: 'short' | 'narrow' = 'short') =>
  new Intl.DateTimeFormat(intlLocale(lang), { weekday: width, timeZone: 'UTC' }).format(new Date(MONDAY + n * 86_400_000));

const clock = (hhmm: string, lang: string) => formatTime(`2027-01-04T${hhmm}:00+05:30`, lang);
export const shortDay = (iso: string, lang: string) => new Intl.DateTimeFormat(intlLocale(lang), { timeZone: 'Asia/Kolkata', day: 'numeric', month: 'short' }).format(new Date(iso));

/** "Mon, Wed, Fri, 6:30 am to 7:30 am". With batches: "Mon, Wed, Fri, 6:30 am or 6:00 pm". */
export function scheduleLine(card: Card, lang: string, t: (k: string, o?: Record<string, unknown>) => string): string | null {
  const s = card.schedule;
  const batches = card.batches ?? [];
  if (!s) return null;
  const days = s.weekdays.length === 7 ? t('classes.everyDay') : s.weekdays.map((d) => weekdayName(d, lang)).join(', ');
  const time = batches.length > 1 ? [...new Set(batches.map((b) => clock(b.from, lang)))].join(` ${t('classes.or')} `) : s.to ? t('classes.fromTo', { from: clock(s.from, lang), to: clock(s.to, lang) }) : clock(s.from, lang);
  return `${days}, ${time}`;
}

/** Whether one of the class days is on right now (a course is not "happening" between classes). */
export const inClass = (s: Schedule, now: number) => s.times.some(([a, b]) => now >= Date.parse(a) && now <= (b ? Date.parse(b) : Date.parse(a) + 3600_000));

export const SUBJECTS = ['sports', 'arts', 'food', 'health', 'study', 'other'] as const;
export type Subject = (typeof SUBJECTS)[number];
const WORDS: [Subject, RegExp][] = [
  ['health', /yoga|meditation|pranayama|health|wellness|nutrition|first aid/i],
  ['sports', /badminton|cricket|tennis|pickleball|basketball|football|volleyball|swim|chess|carrom|skating|karate|karra|martial|running|cycling|gym|fitness|sport/i],
  ['arts', /dance|kuchipudi|bharatanatyam|music|singing|guitar|keyboard|veena|art\b|painting|drawing|pottery|craft|photo|theatre|mehendi/i],
  ['food', /cook|baking|sweets|recipe|food|kitchen/i],
  ['study', /speaking|english|coding|computer|math|abacus|exam|career|business|finance|language|sanskrit|study|entrepreneur/i],
];
export function subjectOf(card: Card): Subject {
  const hit = WORDS.find(([, re]) => re.test(card.title));
  if (hit) return hit[0];
  return card.intent_category === 'play' ? 'sports' : card.intent_category === 'eat' ? 'food' : ['learn', 'work', 'professional'].includes(card.intent_category) ? 'study' : 'other';
}
