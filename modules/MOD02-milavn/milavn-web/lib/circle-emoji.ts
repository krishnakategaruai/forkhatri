import { CATEGORY_EMOJI } from '@/components/CategoryIcon';
import type { Circle } from '@/lib/api';

const EMOJI: [RegExp, string][] = [
  [/badminton|shuttle/, '🏸'], [/cricket/, '🏏'], [/football|soccer|futsal/, '⚽'], [/clean-?up|plantation|swachh|tree/, '🌿'], [/\brid(e|er|ers|ing)\b|cycl|bike/, '🚴'],
  [/yoga|meditat|pranayam/, '🧘'], [/\brun\b|running|runner|marathon/, '🏃'], [/trek|hik/, '🥾'], [/chess/, '♟️'], [/board ?game|games|ludo|carrom/, '🎲'],
  [/biryani|food|cook|dinner|lunch|breakfast/, '🍛'], [/book|read|chapter/, '📚'], [/photo/, '📷'], [/diwali|deepavali/, '🪔'], [/sankranti|kite/, '🪁'], [/music|sing|bhajan|jam\b|concert/, '🎶'],
  [/coffee|chai|caf[eé]/, '☕'], [/temple|satsang|devotion|spiritual|puja|yatra/, '🙏'], [/travel|trip/, '🧭'], [/startup|business|founder|network/, '💼'], [/famil/, '🏡'],
  [/walk/, '🚶'], [/sport|fitness/, '🏅'], [/samaj|community/, '🤝'],
];
const find = (words: string) => EMOJI.find(([re]) => re.test(words.toLowerCase()))?.[1] ?? null;

/** A picture for a circle: from its name and topic first, then its kind. */
export function circleEmoji(c: Pick<Circle, 'name' | 'circle_type'> & Partial<Circle>): string | null {
  return find(`${c.name} ${c.topic ?? ''}`) ?? find(`${c.kind_label ?? ''} ${c.type_label ?? ''} ${c.circle_type}`);
}
/** A picture for a plan: from its title, then its category. */
export const planEmoji = (title: string, category?: string | null) => find(title) ?? CATEGORY_EMOJI[category ?? ''] ?? '✨';
