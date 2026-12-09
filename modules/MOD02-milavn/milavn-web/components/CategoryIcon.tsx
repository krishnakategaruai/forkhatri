/* One emoji per activity category (intent_category enum), the same set everywhere in Milavn. */

export const CATEGORY_EMOJI: Record<string, string> = { play: '🏸', meet: '☕', eat: '🍛', learn: '📚', work: '💼', explore: '🥾', celebrate: '🎉', help: '🤝', professional: '🎤' };

export default function CategoryIcon({ category, size = 20, className }: { category: string | null | undefined; size?: number; className?: string }) {
  return <span className={`emo${className ? ` ${className}` : ''}`} style={{ fontSize: size }} aria-hidden="true">{(category && CATEGORY_EMOJI[category]) || '✨'}</span>;
}
