/* Milavn's own look (owner, 25 Dec 2026: "do improve design very innovatively").
 * Every circle has its own cloth: one block-print pattern and one set of dyes, worked out from its id, so it is
 * always the same everywhere. A circle's plans wear that cloth; a plan outside any circle gets its own.
 * Nothing is stored and nothing is fetched: the art is drawn from the id. */

export type Dye = { name: string; bg: string; ink: string; a: string; b: string; st: string; si: string };
// Named after the dyes they borrow from. `ink` reads on `bg`; `a` and `b` are the two printing colours.
// `st` is the cloth laid behind that poster on Home's stage (always a different dye), `si` the ink on it.
export const DYES: Dye[] = [
  { name: 'indigo', bg: '#1f2c73', ink: '#fff4de', a: '#ef6a4c', b: '#f6bd4b', st: '#f3b63c', si: '#231405' },
  { name: 'madder', bg: '#9e2a22', ink: '#fff2df', a: '#f6bd4b', b: '#24336f', st: '#f4c9b8', si: '#3a0f12' },
  { name: 'turmeric', bg: '#f0b02f', ink: '#2b1707', a: '#b3271f', b: '#17497a', st: '#1d5a63', si: '#fff6e2' },
  { name: 'leaf', bg: '#0f5242', ink: '#fbf2da', a: '#f3a532', b: '#ef7050', st: '#f5b0a2', si: '#33100f' },
  { name: 'plum', bg: '#621f58', ink: '#ffefe2', a: '#f98f62', b: '#f7c85a', st: '#f6b15e', si: '#2f0f24' },
  { name: 'peacock', bg: '#0b5b72', ink: '#fef5e0', a: '#ffb93f', b: '#f4705a', st: '#f0c04e', si: '#1b1c14' },
  { name: 'lotus', bg: '#f2a79f', ink: '#3b0e1f', a: '#a4203b', b: '#22407a', st: '#8f1f3c', si: '#ffeee6' },
  { name: 'cream', bg: '#f6e4bf', ink: '#2c1a11', a: '#b5321f', b: '#1d3f73', st: '#b83a26', si: '#fff3e0' },
];
export const MOTIFS = ['rosette', 'star', 'leaf', 'scale', 'ikat', 'dots'] as const;
export type Motif = (typeof MOTIFS)[number];

function hash(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i += 1) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
  h ^= h >>> 15; h = Math.imul(h, 2246822507); h ^= h >>> 13;
  return h >>> 0;
}

export type Art = { dye: Dye; motif: Motif; n: number };
export function artOf(seed: string): Art {
  const n = hash(seed || 'milavn');
  return { dye: DYES[n % DYES.length], motif: MOTIFS[(n >>> 5) % MOTIFS.length], n };
}
/** A plan wears its circle's cloth. */
export const planSeed = (c: { id: string; circle_id?: string | null }) => c.circle_id ?? c.id;
export const dyeVars = (d: Dye) => ({ '--bg': d.bg, '--ink': d.ink, '--a': d.a, '--b': d.b }) as React.CSSProperties;

/* Stock photos that do not show what they claim to (a fair for yoga, a lecture for a book club, another
 * company's shirts for a run): never shown; the plan's own art takes their place. */
const MISFITS = ['explore', 'help', 'kw-bookclub', 'kw-cleanup', 'kw-cycling', 'kw-festival', 'kw-founders', 'kw-running', 'kw-yoga', 'learn', 'meet', 'professional', 'work'];
export const isMisfit = (path: string) => path.startsWith('/assets/covers/') && MISFITS.includes(path.slice(15).replace('.jpg', ''));
