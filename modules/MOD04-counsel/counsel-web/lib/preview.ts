import type { Card } from "@/lib/api";

/* What a card already knew about a person, so their page opens with their face and name in place
   while the rest loads. Kept in memory only, for this visit. */
const seen = new Map<string, Card>();
export const rememberCard = (c: Card) => { seen.set(c.id, c); };
export const previewOf = (id: string) => seen.get(id) ?? null;
