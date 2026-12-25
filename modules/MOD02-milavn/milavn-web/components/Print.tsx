/* One circle's (or plan's) cloth, drawn as a repeating SVG block print. See lib/art.ts. */
import { useId, type ReactNode } from 'react';

import { artOf, type Art } from '@/lib/art';

const around = (n: number, f: (deg: number) => ReactNode) => Array.from({ length: n }, (_, i) => f((360 / n) * i));
const CORNERS = [[0, 0], [80, 0], [0, 80], [80, 80]];

function tile({ dye: { ink, a, b }, motif }: Art): { w: number; h: number; draw: ReactNode } {
  if (motif === 'rosette') return { w: 80, h: 80, draw: (<>
    <circle cx="40" cy="40" r="33" fill="none" stroke={ink} strokeWidth="2.4" strokeDasharray="0 6.1" strokeLinecap="round" />
    {around(8, (d) => <ellipse key={d} cx="40" cy="22" rx="5.4" ry="10" fill={a} transform={`rotate(${d} 40 40)`} />)}
    {around(8, (d) => <circle key={d} cx="40" cy="27" r="1.9" fill={ink} transform={`rotate(${d + 22.5} 40 40)`} />)}
    <circle cx="40" cy="40" r="7.5" fill={b} /><circle cx="40" cy="40" r="2.6" fill={ink} />
    {CORNERS.map(([x, y]) => <g key={`${x}${y}`} transform={`translate(${x} ${y})`}>{around(4, (d) => <ellipse key={d} cy="-8" rx="4" ry="7" fill={b} transform={`rotate(${d})`} />)}<circle r="3" fill={a} /></g>)}
  </>) };
  if (motif === 'star') return { w: 80, h: 80, draw: (<>
    <path d="M0 40H80M40 0V80" stroke={ink} strokeOpacity="0.35" strokeWidth="1.2" />
    <g transform="translate(40 40)"><rect x="-19" y="-19" width="38" height="38" fill={a} /><rect x="-19" y="-19" width="38" height="38" fill={a} transform="rotate(45)" />
      <rect x="-12" y="-12" width="24" height="24" fill="none" stroke={ink} strokeWidth="1.8" transform="rotate(22.5)" /><circle r="7" fill={b} /><circle r="2.4" fill={ink} /></g>
    {CORNERS.map(([x, y]) => <g key={`${x}${y}`} transform={`translate(${x} ${y}) rotate(45)`}><rect x="-8" y="-8" width="16" height="16" fill={b} /><rect x="-3.4" y="-3.4" width="6.8" height="6.8" fill={ink} /></g>)}
  </>) };
  if (motif === 'leaf') {
    const leaf = 'M0-20C15-7 13 12 0 20C-13 12-15-7 0-20Z';
    return { w: 72, h: 84, draw: (<>
      {[[18, 21, 14, a, b], [54, 63, -14, b, a]].map(([x, y, r, o, i]) => <g key={String(x)} transform={`translate(${x} ${y}) rotate(${r})`}><path d={leaf} fill={o as string} /><path d={leaf} fill={i as string} transform="translate(0 3) scale(0.5)" /><circle cy="4" r="2.4" fill={ink} /></g>)}
      {[[54, 21], [18, 63]].map(([x, y]) => <g key={x} transform={`translate(${x} ${y})`}>{around(6, (d) => <circle key={d} cy="-7" r="1.9" fill={ink} transform={`rotate(${d})`} />)}<circle r="2.6" fill={a} /></g>)}
    </>) };
  }
  if (motif === 'scale') return { w: 60, h: 30, draw: [[30, -15], [0, 0], [60, 0], [30, 15], [0, 30], [60, 30], [30, 45]].map(([x, y]) => (
    <g key={`${x}${y}`} transform={`translate(${x} ${y})`}><circle r="29" fill={b} /><circle r="24" fill={a} /><circle r="17" fill={ink} /><circle r="13" fill={b} /><circle r="6" fill={a} /></g>)) };
  if (motif === 'ikat') return { w: 56, h: 80, draw: [[28, 40, a, b], [0, 0, b, a], [56, 0, b, a], [0, 80, b, a], [56, 80, b, a]].map(([x, y, o, i]) => (
    <g key={`${x}${y}`} transform={`translate(${x} ${y})`}><path d="M0-34L22 0L0 34L-22 0Z" fill={o as string} /><path d="M0-24L15 0L0 24L-15 0Z" fill={ink} /><path d="M0-17L10 0L0 17L-10 0Z" fill={i as string} /><path d="M0-7L4 0L0 7L-4 0Z" fill={ink} /></g>)) };
  return { w: 64, h: 64, draw: (<>
    {around(12, (d) => <circle key={d} cx="32" cy="11" r="2.7" fill={ink} transform={`rotate(${d} 32 32)`} />)}
    {around(6, (d) => <circle key={d} cx="32" cy="21" r="3" fill={a} transform={`rotate(${d} 32 32)`} />)}
    <circle cx="32" cy="32" r="4" fill={b} />
    {[[0, 0], [64, 0], [0, 64], [64, 64]].map(([x, y]) => <circle key={`${x}${y}`} cx={x} cy={y} r="6" fill={b} />)}
  </>) };
}

export default function Print({ seed, scale = 1, className }: { seed: string; scale?: number; className?: string }) {
  const id = `pr${useId().replace(/[^a-zA-Z0-9]/g, '')}`;
  const art = artOf(seed);
  const { w, h, draw } = tile(art);
  return (
    <svg className={`prt${className ? ` ${className}` : ''}`} width="100%" height="100%" aria-hidden="true" focusable="false">
      <defs><pattern id={id} width={w} height={h} patternUnits="userSpaceOnUse" patternTransform={`scale(${scale})`}>{draw}</pattern></defs>
      <rect width="100%" height="100%" fill={art.dye.bg} /><rect width="100%" height="100%" fill={`url(#${id})`} />
    </svg>
  );
}

/** The emoji on a sun of petals: the heart of a poster or a circle card. */
export function Medal({ emoji }: { emoji: string }) {
  return (
    <span className="mdl" aria-hidden="true">
      <svg viewBox="-50 -50 100 100">{around(16, (d) => <ellipse key={d} cy="-37" rx="8.6" ry="13" fill="var(--a)" transform={`rotate(${d})`} />)}<circle r="37" fill="var(--b)" /><circle r="33" fill="var(--bg)" /><circle r="29.5" fill="none" stroke="var(--ink)" strokeWidth="1.3" strokeDasharray="0 4.63" strokeLinecap="round" /></svg>
      <span>{emoji}</span>
    </span>
  );
}

/** Small square version for lists. */
export function ArtThumb({ seed, emoji }: { seed: string; emoji: string }) {
  return <span className="athumb"><Print seed={seed} scale={0.42} /><i>{emoji}</i></span>;
}
