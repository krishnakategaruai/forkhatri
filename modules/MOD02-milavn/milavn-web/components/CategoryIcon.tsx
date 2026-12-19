/* One emoji per activity category (intent_category enum), the same set everywhere in Milavn.
 * [2026-12-19] `animated`: where the picture is large (a plan with no photo), the emoji comes alive once
 * when it scrolls into view, using Google's animated version of the same emoji (AnimatedEmoji). */

import AnimatedEmoji, { hasAnimation } from '@/components/AnimatedEmoji';

export const CATEGORY_EMOJI: Record<string, string> = { play: '🏸', meet: '☕', eat: '🍛', learn: '📚', work: '💼', explore: '🥾', celebrate: '🎉', help: '🤝', professional: '🎤' };

export default function CategoryIcon({ category, size = 20, className, animated = false }: { category: string | null | undefined; size?: number; className?: string; animated?: boolean }) {
  const emoji = (category && CATEGORY_EMOJI[category]) || '✨';
  if (animated && hasAnimation(emoji)) return <AnimatedEmoji emoji={emoji} size={Math.round(size * 1.15)} />;
  return <span className={`emo${className ? ` ${className}` : ''}`} style={{ fontSize: size }} aria-hidden="true">{emoji}</span>;
}
