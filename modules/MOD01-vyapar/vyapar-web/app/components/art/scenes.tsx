// Vyapar's own drawings: one small scene per kind of work, all by the same
// rules so they read as one set. Ink outline, flat colour, a ground line, no
// gradients, no text a reader would have to translate. Colours are the --art-*
// tokens (art-2026-12.css), so every scene follows light and dark. Each is drawn
// in a 160 x 110 box and stands on y = 100. Classes a-* are the moving parts.
import type { ReactNode } from "react";

const K = "var(--art-ink)", P = "var(--art-paper)", Y = "var(--art-marigold)", R = "var(--art-brick)", B = "var(--art-neel)", G = "var(--art-leaf)", S = "var(--art-sky)", W = "var(--art-wood)", M = "var(--art-metal)";
const thin = { strokeWidth: 1.6 };
const none = { stroke: "none" };
const line = { fill: "none" };

const steam = (x: number, y: number) => (
  <g className="a-steam" {...line} {...thin}>
    <path d={`M${x} ${y}q-5-6 0-12t0-12`} /><path d={`M${x + 12} ${y}q-5-6 0-12t0-12`} /><path d={`M${x + 24} ${y}q-5-6 0-12t0-12`} />
  </g>
);
const wheel = (x: number, y: number, r: number) => (
  <g className="a-spin"><circle cx={x} cy={y} r={r} fill={K} /><circle cx={x} cy={y} r={r * 0.5} fill={P} {...thin} /><path d={`M${x - r * 0.5} ${y}h${r}M${x} ${y - r * 0.5}v${r}`} {...thin} /></g>
);
const spark = (x: number, y: number, s = 5) => <path className="a-twinkle" d={`M${x} ${y - s}q0 ${s} ${s} ${s}q-${s} 0-${s} ${s}q0-${s}-${s}-${s}q${s} 0 ${s}-${s}`} fill={Y} {...none} />;

/** A striped awning from x, w wide, with n scallops. */
export function Awning({ x, y, w, n, c }: { x: number; y: number; w: number; n: number; c: string }) {
  const s = w / n;
  return (
    <g>
      {Array.from({ length: n }, (_, i) => (
        <path key={i} d={`M${x + i * s + 2 * (i === 0 ? 1 : 0)} ${y}h${s}v14a${s / 2} ${s / 2} 0 0 1-${s} 0z`} fill={i % 2 ? P : c} />
      ))}
    </g>
  );
}

export const SCENES = {
  tap: (
    <>
      <path d="M8 26h54v-8h10v8h14q18 0 18 18v6H88v-4q0-6-6-6H8z" fill={M} /><path d="M54 10h26v8H54z" fill={R} /><path d="M86 50h20v8H86z" fill={M} />
      <path className="a-drop" d="M96 62q7 9 0 13q-7-4 0-13z" fill={S} />
      <path d="M72 78h48l-6 22H78z" fill={B} /><ellipse cx="96" cy="78" rx="24" ry="5" fill={S} /><path d="M72 78q24-26 48 0" {...line} />
      <path d="M128 100q2-16 14-16t12 16z" fill={G} {...thin} />
    </>
  ),
  bulb: (
    <>
      <path d="M70 0v22" /><g className="a-swing"><path d="M62 22h16v10H62z" fill={K} /><path d="M58 50a12 12 0 1 1 24 0q0 6-5 10H63q-5-4-5-10z" fill={Y} transform="translate(0 -4)" /><path d="M66 48l4-6 4 6" {...line} {...thin} /></g>
      <g className="a-twinkle" {...line} {...thin}><path d="M44 48h-8M96 48h8M50 30l-6-6M90 30l6-6M50 66l-6 6M90 66l6 6" /></g>
      <rect x="112" y="58" width="34" height="34" rx="6" fill={P} /><circle cx="123" cy="75" r="2.6" fill={K} /><circle cx="135" cy="75" r="2.6" fill={K} />
      <path d="M8 96q22 0 26-14" {...line} /><path d="M26 70h18l-3 14H29z" fill={R} /><path d="M31 62v8M39 62v8" />
    </>
  ),
  paint: (
    <>
      <rect x="14" y="8" width="84" height="92" fill={P} /><path className="a-paint" d="M14 8h50v62q-6 6-12 0t-12 4-14-2-12 0z" fill={Y} {...none} /><rect x="14" y="8" width="84" height="92" {...line} />
      <g className="a-roll"><rect x="34" y="26" width="46" height="16" rx="5" fill={R} /><path d="M80 34h12v20H64v10" {...line} /><path d="M60 62h9v24h-9z" fill={W} /></g>
      <path d="M108 70h38l-4 30h-30z" fill={M} /><path d="M108 70h38v7q-5 6-9 1-4 12-8 2-6 5-10-1-6 3-11-2z" fill={Y} /><path d="M108 70q19-22 38 0" {...line} />
    </>
  ),
  wood: (
    <>
      <path d="M18 100l10-32M52 100L42 68M110 100l10-32M144 100l-10-32" /><rect x="8" y="58" width="146" height="11" rx="2" fill={W} /><path d="M20 63h18M60 65h22M112 63h20" {...thin} />
      <g className="a-saw"><path d="M44 52l58-24 4 9-56 21z" fill={M} /><path d="M100 24q20-6 22 8 0 12-14 10z" fill={R} /><circle cx="111" cy="33" r="3.4" fill={P} {...thin} /></g>
      <path d="M22 58V34" stroke={W} strokeWidth="6" /><path d="M10 24h20q6 0 6 8H10z" fill={M} />
    </>
  ),
  tools: (
    <>
      <path d="M58 56V22q-9-4-9-13l7 6 9-1 4-9q9 8 0 17v34z" fill={M} transform="translate(-6 2)" /><path d="M88 58V34h10v24z" fill={Y} /><path d="M93 34V10" strokeWidth="3.4" /><path d="M118 58V28" stroke={W} strokeWidth="6" /><path d="M106 14h20q8 0 8 9h-28z" fill={M} />
      <rect x="28" y="56" width="110" height="44" rx="6" fill={R} /><path d="M28 74h110" /><rect x="74" y="68" width="18" height="12" rx="2" fill={Y} /><path d="M10 100q2-14 10-14t8 14" fill={G} {...thin} />
    </>
  ),
  cool: (
    <>
      <rect x="18" y="12" width="112" height="38" rx="8" fill={P} /><path d="M28 40h92" /><path d="M34 34h40" {...thin} /><circle cx="116" cy="24" r="3" fill={G} {...thin} />
      <g className="a-steam" {...line} stroke={B}><path d="M42 60q-6 8 0 16t0 14" /><path d="M68 60q-6 8 0 16t0 14" /><path d="M94 60q-6 8 0 16t0 14" /></g>
      <path d="M122 100V78l8-8 8 8v22z" fill={Y} /><path d="M146 100V64h-8" />
    </>
  ),
  scooter: (
    <>
      <g className="a-dash" {...line} {...thin}><path d="M2 60h18M8 72h14M0 84h12" /></g>
      <g className="a-ride"><rect x="34" y="28" width="38" height="34" rx="4" fill={Y} /><path d="M34 40h38M53 28v12" {...thin} />
        <path d="M34 66h42l6 14h22l8-40h10" {...line} strokeWidth="4" /><path d="M32 66h46q6 0 7 6l3 10H52q-2-12-20-9z" fill={R} /><path d="M104 80l9-42 12 2-3 36q-6 8-18 4z" fill={R} /><path d="M110 34l14-6" strokeWidth="4" /><circle cx="126" cy="44" r="4" fill={P} {...thin} />
        {wheel(48, 88, 12)}{wheel(124, 88, 12)}</g>
    </>
  ),
  auto: (
    <>
      <g className="a-dash" {...line} {...thin}><path d="M0 58h12M2 72h10" /></g>
      <g className="a-ride"><path d="M24 24q2-10 14-10h54q14 0 22 22l6 16H24z" fill={K} /><path d="M22 52h98q18 0 20 32H22z" fill={Y} /><path d="M36 24h22v28H36zM66 24h26q8 4 12 28H66z" fill={S} /><path d="M66 52v32M22 66h44" {...thin} /><circle cx="134" cy="66" r="4" fill={P} {...thin} /><path d="M104 60h16" {...thin} />
        {wheel(44, 88, 12)}{wheel(124, 88, 12)}</g>
    </>
  ),
  parcels: (
    <>
      <rect x="22" y="54" width="52" height="46" rx="3" fill={W} /><path d="M42 54h12v16l-6-4-6 4z" fill={P} {...thin} /><rect x="78" y="64" width="44" height="36" rx="3" fill={Y} /><path d="M78 76h44M100 64v36" {...thin} /><g className="a-drop-in"><rect x="38" y="22" width="40" height="32" rx="3" fill={R} /><path d="M52 22h12v12l-6-3-6 3z" fill={P} {...thin} /></g><path d="M134 100V34h10M126 100h24" /><path d="M126 96h24" strokeWidth="5" stroke={B} />
    </>
  ),
  pot: (
    <>
      {steam(66, 34)}
      <path d="M34 48h88q0 34-28 34H62q-28 0-28-34z" fill={M} /><path d="M34 52q-16-4-16 8 2 8 18 4M122 52q16-4 16 8-2 8-18 4" {...line} /><ellipse cx="78" cy="48" rx="44" ry="8" fill={Y} /><circle cx="62" cy="47" r="3" fill={R} {...none} /><circle cx="84" cy="50" r="3" fill={G} {...none} /><circle cx="98" cy="46" r="3" fill={R} {...none} /><path d="M98 44l26-32" stroke={W} strokeWidth="5" />
      <g className="a-flame"><path d="M60 96q-6-8 2-14 6 6 2 14zM76 96q-6-10 2-16 8 8 2 16zM92 96q-6-8 2-14 6 6 2 14z" fill={R} {...thin} /></g><path d="M44 100v-6h68v6z" fill={K} />
    </>
  ),
  cake: (
    <>
      <g className="a-flame"><path d="M80 16q-6 8 0 12 6-4 0-12z" fill={Y} {...thin} /></g><path d="M80 28v14" strokeWidth="4" stroke={R} />
      <path d="M50 42h60v22H50z" fill={P} /><path d="M50 42h60v7q-6 7-10 1-5 8-10 0-5 6-10 0-5 8-10 0-5 6-10 0-5 5-10-1z" fill={R} /><path d="M34 64h92v28H34z" fill={Y} /><path d="M34 64h92v8q-8 8-14 0-8 9-16 0-8 8-16 0-8 9-16 0-8 8-16 0-6 6-14 0z" fill={P} /><path d="M20 92h120l-8 8H28z" fill={M} />
    </>
  ),
  clean: (
    <>
      <path d="M118 6l-18 62" stroke={W} strokeWidth="5" /><path d="M90 66l22 6 4 28H76z" fill={Y} /><path d="M86 100l8-22M98 100l5-20M108 100l2-18" {...thin} />
      <path d="M26 62h42l-6 38H32z" fill={B} /><path d="M26 62q21-28 42 0" {...line} /><path d="M24 62q6-12 14-6 8-12 16-2 10-6 16 8z" fill={P} /><g className="a-bubble"><circle cx="40" cy="38" r="5" fill={P} {...thin} /><circle cx="56" cy="26" r="3.4" fill={P} {...thin} /></g>{spark(136, 40, 7)}{spark(18, 30)}
    </>
  ),
  plant: (
    <>
      <path d="M70 62V30" {...line} /><g className="a-sway"><path d="M70 46q-26 2-28-22 26-2 28 22zM70 36q4-26 32-24 0 28-32 24zM70 60q6-18 28-14-4 20-28 14z" fill={G} /></g><path d="M48 62h44l-6 38H54z" fill={R} /><path d="M46 60h48v10H46z" fill={R} />
      <path d="M108 74h30v26h-30z" fill={M} /><path d="M138 82l14-12 4 5" {...line} /><path d="M108 74q15-16 30 0" {...line} />
    </>
  ),
  gate: (
    <>
      <path d="M14 34l28-16 28 16v66H14z" fill={P} /><path d="M10 36l32-20 32 20" {...line} strokeWidth="4" stroke={R} /><rect x="26" y="48" width="32" height="20" rx="2" fill={S} /><rect x="30" y="76" width="24" height="24" fill={B} />
      <path d="M84 100V46M152 100V46M84 58h68M84 92h68M97 52v46M110 52v46M126 52v46M139 52v46" /><g className="a-twinkle"><circle cx="84" cy="40" r="6" fill={Y} /><circle cx="152" cy="40" r="6" fill={Y} /></g>
    </>
  ),
  shop: (
    <>
      <rect x="18" y="38" width="124" height="62" fill={P} /><rect x="26" y="12" width="108" height="20" rx="4" fill={B} /><path d="M50 22h60" stroke={P} strokeWidth="3" strokeDasharray="14 6" />
      <rect x="28" y="54" width="62" height="28" fill={S} /><path d="M28 68h62" {...thin} /><path d="M34 68v-8h7v8zM46 68V58h6v10zM58 68v-7h9v7zM74 68V57h6v11z" fill={Y} {...thin} /><path d="M24 82h70v18H24z" fill={W} /><rect x="102" y="54" width="28" height="46" fill={R} /><circle cx="124" cy="78" r="2" fill={Y} {...none} />
      <Awning x={14} y={34} w={132} n={8} c={R} />
    </>
  ),
  shut: (
    <>
      <rect x="18" y="38" width="124" height="62" fill={P} /><rect x="26" y="12" width="108" height="20" rx="4" fill={B} /><path d="M50 22h60" stroke={P} strokeWidth="3" strokeDasharray="14 6" />
      <g className="a-shutter"><rect x="28" y="50" width="104" height="50" fill={M} /><path d="M28 60h104M28 70h104M28 80h104M28 90h104" {...thin} /></g><circle cx="80" cy="95" r="3" fill={K} /><Awning x={14} y={34} w={132} n={8} c={Y} />
      <path d="M150 14a9 9 0 1 0 6 15 11 11 0 0 1-6-15z" fill={Y} {...thin} />
    </>
  ),
  ledger: (
    <>
      <path d="M12 40q22-10 44 0 22-10 44 0v48q-22-10-44 0-22-10-44 0z" fill={P} /><path d="M56 40v48" /><path className="a-write" d="M22 52h24M22 62h20M22 72h24M66 52h24M66 62h16" {...line} {...thin} stroke={B} /><path d="M12 40v48" stroke={R} strokeWidth="5" />
      <rect x="108" y="22" width="40" height="54" rx="5" fill={K} /><rect x="114" y="28" width="28" height="11" rx="2" fill={G} {...none} /><path d="M118 48h2M127 48h2M136 48h2M118 57h2M127 57h2M136 57h2M118 66h2M127 66h2" stroke={P} strokeWidth="5" />
      <g className="a-drop-in"><ellipse cx="128" cy="96" rx="15" ry="5" fill={Y} /><ellipse cx="128" cy="90" rx="15" ry="5" fill={Y} /><ellipse cx="128" cy="84" rx="15" ry="5" fill={Y} /></g>
    </>
  ),
  phone: (
    <>
      <g className="a-ring"><rect x="50" y="12" width="48" height="88" rx="9" fill={K} /><rect x="55" y="22" width="38" height="62" rx="3" fill={P} {...none} /><circle cx="74" cy="44" r="10" fill={Y} {...none} /><path d="M61 76q13-20 26 0z" fill={B} {...none} /></g>
      <path d="M106 18h38q6 0 6 6v18q0 6-6 6h-22l-9 9v-9h-7q-5 0-5-6V24q0-6 5-6z" fill={G} /><path d="M112 29h28M112 38h18" {...thin} stroke={P} /><g className="a-twinkle" {...line}><path d="M38 34q-9 14 0 30M28 26q-14 22 0 46" /></g><path d="M112 100h34" strokeWidth="5" stroke={W} />
    </>
  ),
  laptop: (
    <>
      <rect x="32" y="18" width="96" height="66" rx="7" fill={K} /><rect x="39" y="25" width="82" height="52" rx="2" fill={P} {...none} />
      <g className="a-type" {...line} strokeWidth="3.4"><path d="M47 36h20" stroke={R} /><path d="M53 45h34" stroke={B} /><path d="M53 54h18M77 54h22" stroke={G} /><path d="M47 63h28" stroke={Y} /></g>
      <path d="M16 84h128l-8 12q-1 4-6 4H30q-5 0-6-4z" fill={M} /><path d="M68 90h24" {...thin} /><path d="M6 100V84h12v16z" fill={Y} /><path d="M9 84q-4-10 3-16 6 6 2 16" fill={G} {...thin} />
    </>
  ),
  plan: (
    <>
      <path d="M14 22h100v70H14z" fill={B} /><path d="M32 78V52l32-20 32 20v26z" {...line} stroke={P} /><path d="M56 78V60h16v18M40 56h8v8h-8zM80 56h8v8h-8z" {...line} {...thin} stroke={P} /><path d="M14 92q-8-4 0-10M114 22q8 4 0 10" {...line} />
      <g className="a-sway2"><path d="M140 12l-16 74 6 10 6-7 14-74z" fill={Y} /><path d="M124 86l12 3" {...thin} /></g><path d="M20 100h96" strokeWidth="5" stroke={W} />
    </>
  ),
  camera: (
    <>
      <path d="M78 66l-24 34M82 66v34M86 66l24 34" /><rect x="40" y="24" width="80" height="46" rx="8" fill={K} /><path d="M58 24l6-10h28l6 10z" fill={K} /><circle cx="80" cy="47" r="17" fill={M} /><circle cx="80" cy="47" r="9" fill={B} /><path d="M75 43q3-4 7-3" stroke={P} {...line} {...thin} /><rect x="102" y="31" width="11" height="7" rx="1" fill={Y} {...none} />
      <g className="a-flash"><path d="M132 14l4 10 10 3-10 4-4 10-4-10-10-4 10-3z" fill={Y} {...thin} /></g><path d="M10 100V74h24v26z" fill={R} /><path d="M10 84h24" {...thin} />
    </>
  ),
  sewing: (
    <>
      <path d="M26 78h112v10H26z" fill={W} /><path d="M36 88v12M128 88v12" /><path d="M112 76V34q0-12-12-12H44q-10 0-10 12v12h16v-6h36v36z" fill={K} /><circle cx="118" cy="44" r="10" fill={M} /><circle cx="118" cy="44" r="3" fill={R} /><path d="M54 32h34" stroke={Y} {...thin} /><path className="a-needle" d="M42 46v22" strokeWidth="2.6" /><path d="M78 22V10h10v12" fill={R} /><path d="M10 78q20-10 34-4l14 4q-6 20-20 16-18-4-28 6z" fill={Y} /><path d="M20 80q10-4 18-1M22 88q10-4 16-1" {...thin} {...line} />
    </>
  ),
  mirror: (
    <>
      <ellipse cx="60" cy="48" rx="32" ry="38" fill={Y} /><ellipse cx="60" cy="48" rx="25" ry="31" fill={S} /><path d="M46 36l12-12M44 50l24-24" stroke={P} {...line} /><path d="M60 86v14M42 100h36" />
      <g className="a-snip"><path d="M132 22l-24 50M106 22l24 50" strokeWidth="4" stroke={M} /><circle cx="105" cy="82" r="9" {...line} stroke={R} strokeWidth="5" /><circle cx="133" cy="82" r="9" {...line} stroke={R} strokeWidth="5" /></g>{spark(24, 18, 6)}{spark(146, 14)}
    </>
  ),
  board: (
    <>
      <rect x="22" y="10" width="104" height="62" rx="4" fill={W} /><rect x="28" y="16" width="92" height="50" fill={G} /><g className="a-write" {...line} stroke={P} strokeWidth="2.4"><path d="M38 54l16-28 16 28zM54 26v28" /><path d="M82 30h26M82 40h20M82 50h26" /></g><path d="M40 72l-10 28M108 72l10 28" />
      <path d="M118 92h36v8h-36z" fill={R} /><path d="M122 84h30v8h-30z" fill={Y} /><path d="M118 76h30v8h-30z" fill={B} /><path d="M132 76q-8-14 2-14 12-2 8 14z" fill={R} /><path d="M135 62l3-6" {...thin} />
    </>
  ),
  clinic: (
    <>
      <path d="M48 38V26q0-6 6-6h36q6 0 6 6v12" {...line} strokeWidth="4" /><rect x="22" y="38" width="100" height="62" rx="9" fill={P} /><path d="M22 60h100" /><rect x="56" y="46" width="32" height="32" rx="6" fill={R} /><path d="M72 53v18M63 62h18" stroke={P} strokeWidth="5" />
      <path className="a-beat" d="M30 88h22l5-9 7 16 6-12 4 5h40" {...line} stroke={B} /><path d="M130 100V70h18v30z" fill={G} /><path d="M127 62h24v9h-24z" fill={P} /><path d="M130 84h18" {...thin} />
    </>
  ),
  party: (
    <>
      <path d="M2 10q38 26 76 8t80-6" {...line} /><g className="a-lights">{[[18, 18, R], [42, 24, Y], [66, 22, G], [92, 15, B], [116, 13, Y], [140, 15, R]].map(([x, y, c]) => <circle key={String(x)} cx={x} cy={Number(y) + 5} r="5.4" fill={String(c)} {...thin} />)}</g>
      <path d="M80 34L22 62h116z" fill={R} /><path d="M80 34L60 62h40z" fill={P} /><path d="M80 34V26l12 4-12 4" fill={Y} {...thin} /><path d="M26 62v38M134 62v38" /><path d="M26 62q4 22 18 38M134 62q-4 22-18 38" {...line} /><path d="M60 100V84h40v16z" fill={W} /><path d="M56 84h48" strokeWidth="4" /><path d="M72 82q8-14 16 0z" fill={Y} {...thin} />
    </>
  ),
  build: (
    <>
      <g fill={R}><path d="M12 84h30v16H12zM42 84h30v16H42zM72 84h30v16H72zM27 68h30v16H27zM57 68h30v16H57z" /></g><g className="a-drop-in"><path d="M42 52h30v16H42z" fill={R} /></g>
      <path d="M104 62q0-28 24-28t24 28z" fill={Y} /><path d="M120 35v-5h16v5M128 34v14" /><path d="M98 62h60v7H98z" fill={Y} /><path d="M118 100V70M138 100V70M118 84h20" /><path d="M20 52l20-16 8 12z" fill={M} /><path d="M20 52L8 58" strokeWidth="5" stroke={W} />
    </>
  ),
  loud: (
    <>
      <g className="a-ring"><path d="M40 44h20l50-26v62L60 58H40q-8 0-8-7t8-7z" fill={R} /><path d="M60 44v14" /><ellipse cx="110" cy="49" rx="8" ry="31" fill={Y} /><path d="M46 58l8 30h12l-6-30z" fill={K} /></g><g className="a-twinkle" {...line}><path d="M128 30l14-10M130 49h18M128 68l14 10" /></g><path d="M18 100h70" strokeWidth="5" stroke={W} />
    </>
  ),
  scales: (
    <>
      <path d="M80 18v74" strokeWidth="4" /><path d="M54 100q4-10 26-10t26 10z" fill={W} /><circle cx="80" cy="16" r="6" fill={Y} /><g className="a-tilt"><path d="M34 32h92" strokeWidth="4" /><path d="M34 32L18 66h32zM126 32l-16 34h32z" {...line} {...thin} /><path d="M14 66h40q-4 14-20 14T14 66zM106 66h40q-4 14-20 14t-20-14z" fill={Y} /></g>
    </>
  ),
  chai: (
    <>
      {steam(66, 34)}
      <path d="M50 38h56l-7 54H57z" fill={P} /><path d="M52 50h52l-5 42H57z" fill={W} /><path d="M50 38h56l-7 54H57z" {...line} /><path d="M62 56l2 26" stroke={P} {...line} /><ellipse cx="78" cy="96" rx="42" ry="5" fill={M} /><circle cx="128" cy="86" r="12" fill={Y} /><path d="M124 83h1M131 84h1M127 90h1" strokeWidth="3" />
    </>
  ),
} satisfies Record<string, ReactNode>;

export type SceneName = keyof typeof SCENES;
