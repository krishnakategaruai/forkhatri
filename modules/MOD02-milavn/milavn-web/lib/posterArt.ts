/* How Milavn makes a poster for an event whose organiser did not add one. Nothing here is random: what the event is
 * chooses the typeface and the colours, and its id chooses between them, so the same event always looks the same. */

import type { Card } from '@/lib/api';

export type Face = 'loud' | 'classic' | 'warm';
export type Layout = 'duo' | 'under' | 'over' | 'round';
/** A colour's hue and strength (oklch). The stylesheet picks the lightness, so words on it can always be read. */
export type Tone = { h: number; c: number };
export type Ink = { bg: string; ink: string; tone: Tone; light?: boolean }; // light: dark words on a light colour
export type Art = Ink & { face: Face; layout: Layout; size: number };

const INKS: Record<string, Ink> = {
  forest: { bg: '#0f3b2c', ink: '#d6f36b', tone: { h: 162, c: 0.1 } },
  cobalt: { bg: '#1d35d6', ink: '#f4f1e6', tone: { h: 266, c: 0.17 } },
  tomato: { bg: '#d93a1f', ink: '#fff1dc', tone: { h: 32, c: 0.15 } },
  marigold: { bg: '#f6b01e', ink: '#2b1204', tone: { h: 70, c: 0.11 }, light: true },
  plum: { bg: '#47123f', ink: '#ffb9d6', tone: { h: 338, c: 0.14 } },
  sky: { bg: '#b4d9f7', ink: '#0d2163', tone: { h: 250, c: 0.13 }, light: true },
  sand: { bg: '#f1e6d2', ink: '#a92512', tone: { h: 34, c: 0.12 }, light: true },
  night: { bg: '#12131c', ink: '#f2c879', tone: { h: 75, c: 0.08 } },
  leaf: { bg: '#cfe6b0', ink: '#143d22', tone: { h: 145, c: 0.1 }, light: true },
};

type Kind = { face: Face; inks: string[] };
const SPORT: Kind = { face: 'loud', inks: ['forest', 'cobalt', 'tomato'] };
const STAGE: Kind = { face: 'loud', inks: ['plum', 'cobalt', 'tomato'] };
const TABLE: Kind = { face: 'classic', inks: ['tomato', 'marigold', 'sand'] };
const QUIET: Kind = { face: 'classic', inks: ['night', 'sand', 'forest'] };
const FEAST: Kind = { face: 'classic', inks: ['marigold', 'plum', 'tomato'] };
const GREEN: Kind = { face: 'warm', inks: ['leaf', 'forest', 'sky'] };
const WORK: Kind = { face: 'warm', inks: ['cobalt', 'sky', 'marigold'] };
const HOME: Kind = { face: 'warm', inks: ['marigold', 'sky', 'plum'] };

const KINDS: Record<string, Kind> = {
  badminton: SPORT, cricket: SPORT, football: SPORT, tennis: SPORT, golf: SPORT, gym: SPORT, running: SPORT, cycling: SPORT, swim: SPORT, riding: SPORT, play: SPORT,
  dance: STAGE, music: STAGE, guitar: STAGE,
  biryani: TABLE, cooking: TABLE, dinner: TABLE, coffee: TABLE, eat: TABLE,
  bookclub: QUIET, chess: QUIET, art: QUIET, photowalk: QUIET, yoga: QUIET, learn: QUIET,
  temple: FEAST, festival: FEAST, bathukamma: FEAST, celebrate: FEAST,
  trek: GREEN, cleanup: GREEN, boating: GREEN, explore: GREEN, help: GREEN,
  founders: WORK, talk: WORK, professional: WORK, work: WORK,
  family: HOME, boardgames: HOME, meet: HOME,
};
const LAYOUTS: Layout[] = ['under', 'duo', 'over', 'round'];

const hash = (s: string) => { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return h >>> 0; };
export const isStock = (src: string | null | undefined): boolean => !src || src.startsWith('/assets/covers/');

/* Letter widths as a share of the type size, and line height, for each face. */
const FIT: Record<Face, { w: number; lh: number; max: number }> = { loud: { w: 0.5, lh: 1.04, max: 25 }, classic: { w: 0.55, lh: 1.04, max: 18 }, warm: { w: 0.54, lh: 0.98, max: 18.5 } };

/** The biggest type, in hundredths of the poster's width, at which every word fits and the title stays inside its area. */
export function titleSize(title: string, face: Face, room: number): number {
  const { w, lh, max } = FIT[face];
  const words = title.trim().split(/\s+/);
  const longest = Math.max(1, ...words.map((x) => [...x].length));
  for (let size = Math.min(max, 85 / (longest * w)); size > 7; size -= 0.5) {
    let lines = 1; let x = 0;
    for (const word of words) { const n = [...word].length * w * size; if (x && x + w * size * 0.6 + n > 85) { lines++; x = n; } else x += (x ? w * size * 0.6 : 0) + n; }
    if (lines * lh * size <= room) return size;
  }
  return 7;
}

/** `photo`: the height, in hundredths of the width, that the organiser's own wide photo needs to be seen whole. */
export function artFor(card: Pick<Card, 'id' | 'title' | 'cover_image_url' | 'intent_category'>, photo?: number): Art {
  const key = card.cover_image_url?.match(/\/covers\/(?:kw-)?([a-z]+)\.jpg$/)?.[1] ?? card.intent_category;
  const kind = KINDS[key] ?? KINDS[card.intent_category] ?? HOME;
  const n = hash(card.id);
  const layout = LAYOUTS[photo ? (n % 2) * 2 : n % LAYOUTS.length]; // a whole photo sits above or below the words
  const ink = INKS[kind.inks[Math.floor(n / 7) % kind.inks.length]];
  return { ...ink, face: kind.face, layout, size: titleSize(card.title, kind.face, photo ? 96 - photo : layout === 'duo' ? 50 : layout === 'round' ? 28.5 : 38) };
}

/** The colour an uploaded poster is remembered by: the strongest hue that covers a fair part of it. Black, white and
 * grey posters give almost no colour, which is right. Null when the browser will not let the page read the picture. */
export function toneOf(img: HTMLImageElement): Tone | null {
  try {
    const c = document.createElement('canvas'); c.width = c.height = 24;
    const x = c.getContext('2d', { willReadFrequently: true }); if (!x) return null;
    x.drawImage(img, 0, 0, 24, 24);
    const d = x.getImageData(0, 0, 24, 24).data;
    const bins = Array.from({ length: 12 }, () => ({ a: 0, b: 0, w: 0 }));
    const lin = (v: number) => { const s = v / 255; return s <= 0.04045 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4; };
    for (let i = 0; i < d.length; i += 4) {
      const [r, g, bl] = [lin(d[i]), lin(d[i + 1]), lin(d[i + 2])];
      const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * bl);
      const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * bl);
      const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * bl);
      const a = 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s;
      const b = 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s;
      const chroma = Math.hypot(a, b); if (chroma < 0.03) continue;
      const bin = bins[Math.floor((((Math.atan2(b, a) * 180) / Math.PI + 360) % 360) / 30) % 12];
      bin.a += a * chroma; bin.b += b * chroma; bin.w += chroma;
    }
    const top = bins.reduce((p, q) => (q.w > p.w ? q : p));
    if (top.w < 1.2) return { h: 80, c: 0.012 };
    return { h: Math.round(((Math.atan2(top.b, top.a) * 180) / Math.PI + 360) % 360), c: Math.min(0.15, Math.hypot(top.a, top.b) / top.w) };
  } catch { return null; }
}
export const toneVars = (tone: Tone | null): React.CSSProperties | undefined => (tone ? ({ '--ph': tone.h, '--pc': tone.c.toFixed(3) } as React.CSSProperties) : undefined);
