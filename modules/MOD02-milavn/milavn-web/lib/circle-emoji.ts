import type { Circle } from '@/lib/api';

const EMOJI: [RegExp, string][] = [
  [/badminton|shuttle/, '🏸'], [/cricket/, '🏏'], [/football|soccer/, '⚽'], [/rid(e|er|ers|ing)\b|cycl|bike/, '🚴'], [/run|marathon/, '🏃'], [/trek|hik/, '🥾'], [/yoga|meditat/, '🧘'],
  [/chess|board game|games/, '🎲'], [/book|read/, '📚'], [/photo/, '📷'], [/music|sing/, '🎶'], [/food|cook|dinner|biryani/, '🍲'], [/temple|satsang|bhajan|devotion|spiritual/, '🙏'],
  [/travel|trip/, '🧭'], [/startup|business|founder/, '💼'], [/famil/, '👨‍👩‍👧'], [/sport/, '🏅'], [/fitness|walk/, '🚶'], [/samaj|community/, '🤝'],
];

/** A picture for a circle with no photo: from its name and topic first, then its kind. */
export function circleEmoji(c: Pick<Circle, 'name' | 'circle_type'> & Partial<Circle>): string | null {
  for (const words of [`${c.name} ${c.topic ?? ''}`, `${c.kind_label ?? ''} ${c.type_label ?? ''} ${c.circle_type}`]) {
    const hit = EMOJI.find(([re]) => re.test(words.toLowerCase()));
    if (hit) return hit[1];
  }
  return null;
}
