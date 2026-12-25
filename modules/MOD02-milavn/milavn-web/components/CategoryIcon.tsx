/* One icon per kind of plan (intent_category enum), the same set everywhere in Milavn. */

import { Glyph } from '@/components/Icons';

export const CATEGORY_EMOJI: Record<string, string> = { play: '🏸', meet: '☕', eat: '🍛', learn: '📚', work: '💼', explore: '🥾', celebrate: '🎉', help: '🤝', professional: '🎤' };

export default function CategoryIcon({ category, size = 20, className }: { category: string | null | undefined; size?: number; className?: string }) {
  return <Glyph e={(category && CATEGORY_EMOJI[category]) || '✨'} size={size} className={className} />;
}
