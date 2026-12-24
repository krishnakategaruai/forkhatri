"use client";

// The bazaar street above the greeting: the same shops all day, under the sky
// of the hour in India (morning, day, evening, night). Shutters are up by day,
// lamps come on in the evening; when the page opens a scooter rides past and the
// person from the welcome story walks in, once.
// Paper-cut layers of flat colour, no gradients. Decoration only.
import { useSyncExternalStore } from "react";
import { Awning } from "./scenes";
import Walker from "./Walker";

type Sky = "morning" | "day" | "evening" | "night";
function skyNow(): Sky {
  const h = Number(new Intl.DateTimeFormat("en-GB", { hour: "2-digit", hourCycle: "h23", timeZone: "Asia/Kolkata" }).format(new Date()));
  return h < 5 || h >= 19 ? "night" : h < 9 ? "morning" : h < 16 ? "day" : "evening";
}
const tick = (cb: () => void) => { const id = setInterval(cb, 60_000); return () => clearInterval(id); };

function Shop({ x, w, c, sign, awning, goods }: { x: number; w: number; c: string; sign: string; awning: string; goods: "jars" | "cloth" | "fruit" | "tools" }) {
  const n = Math.round(w / 13);
  return (
    <g>
      <rect x={x} y={62} width={w} height={78} fill={c} />
      <rect x={x + 6} y={68} width={w - 12} height={15} rx={3} fill={sign} />
      <path d={`M${x + 16} 75.5h${w - 32}`} stroke="var(--art-paper)" strokeWidth={2.4} strokeDasharray="11 5" />
      <rect className="st-window" x={x + 8} y={100} width={w - 16} height={26} />
      {goods === "jars" && Array.from({ length: Math.floor((w - 20) / 13) }, (_, i) => <rect key={i} x={x + 13 + i * 13} y={i % 2 ? 110 : 107} width={8} height={i % 2 ? 16 : 19} rx={2} fill={["var(--art-brick)", "var(--art-marigold)", "var(--art-leaf)"][i % 3]} strokeWidth={1.4} />)}
      {goods === "cloth" && Array.from({ length: Math.floor((w - 18) / 12) }, (_, i) => <path key={i} d={`M${x + 12 + i * 12} 100h9v${16 + (i % 3) * 4}q-4.5 4-9 0z`} fill={["var(--art-neel)", "var(--art-brick)", "var(--art-marigold)", "var(--art-leaf)"][i % 4]} strokeWidth={1.4} />)}
      {goods === "fruit" && Array.from({ length: Math.floor((w - 20) / 9) }, (_, i) => <circle key={i} cx={x + 14 + i * 9} cy={122 - (i % 2) * 5} r={4.6} fill={i % 3 ? "var(--art-marigold)" : "var(--art-leaf)"} strokeWidth={1.4} />)}
      {goods === "tools" && <path d={`M${x + 18} 104v16M${x + 30} 104v18M${x + 42} 104v14M${x + 14} 104h8M${x + 38} 104h8`} strokeWidth={3} />}
      <rect x={x + 3} y={126} width={w - 6} height={14} fill="var(--art-wood)" />
      <Awning x={x - 4} y={84} w={w + 8} n={n % 2 ? n : n + 1} c={awning} />
    </g>
  );
}

/** The row of shops, 900 wide, standing on y = 140 of a 150 high box. */
export function Shops() {
  return (
    <>
        <g className="st-far" stroke="none"><path d="M0 150V78h38V62h30v22h34V52h12v-8h16v8h12v34h40V66h44v20h26V56h40v26h36V70h28v18h30V48h10v-9h20v9h10v36h44V64h36v20h40V58h32v28h34V72h40v14h22V50h14v-8h16v8h14v36h42V68h36v82z" /></g>
        <Shop x={14} w={92} c="var(--art-wall1)" sign="var(--art-neel)" awning="var(--art-brick)" goods="jars" />
        <Shop x={122} w={78} c="var(--art-wall2)" sign="var(--art-brick)" awning="var(--art-leaf)" goods="cloth" />
        <g><path d="M222 140V96" stroke="var(--art-wood)" strokeWidth="6" /><path className="a-sway" d="M200 92q-6-22 14-26 8-18 22-4 18 4 10 28-10 14-24 8-16 4-22-6z" fill="var(--art-leaf)" /></g>
        <Shop x={252} w={104} c="var(--art-wall3)" sign="var(--art-leaf)" awning="var(--art-marigold)" goods="fruit" />
        <g><path d="M376 140V72q0-8 9-8" /><circle className="st-lamp" cx="389" cy="67" r="6" fill="var(--art-marigold)" /></g>
        <Shop x={402} w={84} c="var(--art-wall2)" sign="var(--art-neel)" awning="var(--art-neel)" goods="tools" />
        <Shop x={500} w={96} c="var(--art-wall1)" sign="var(--art-brick)" awning="var(--art-marigold)" goods="cloth" />
        <g><path d="M618 140v-42" stroke="var(--art-wood)" strokeWidth="6" /><path className="a-sway" d="M598 96q-8-20 10-26 10-16 24-2 16 6 8 26-10 12-22 8-14 2-20-6z" fill="var(--art-leaf)" /></g>
        <Shop x={648} w={90} c="var(--art-wall3)" sign="var(--art-neel)" awning="var(--art-brick)" goods="jars" />
        <g><path d="M756 140V72q0-8 9-8" /><circle className="st-lamp" cx="769" cy="67" r="6" fill="var(--art-marigold)" /></g>
        <Shop x={784} w={102} c="var(--art-wall2)" sign="var(--art-leaf)" awning="var(--art-neel)" goods="fruit" />
        <path className="st-toran" d="M106 88q8 10 16 0M356 88q23 16 46 0M486 88q7 10 14 0M738 88q23 16 46 0" stroke="var(--art-marigold)" strokeWidth="3.4" strokeDasharray="1 5" />
        <rect className="st-road" x="-10" y="140" width="920" height="12" stroke="none" /><path d="M-10 140h920" />
    </>
  );
}

export default function Street() {
  // The server cannot know the hour the page is looked at: it draws the day.
  const sky = useSyncExternalStore(tick, skyNow, () => "day" as Sky);
  return (
    <div className="vy-street" data-sky={sky} aria-hidden="true">
      <span className="st-sun" />
      <svg className="st-row" viewBox="0 0 900 150" preserveAspectRatio="xMidYMax slice" fill="none" stroke="var(--art-ink)" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
        <Shops />
        <Walker className="st-walker" x={0} y={84} width={32} height={58} />
        <g className="st-scooter"><rect x="0" y="116" width="13" height="12" rx="2" fill="var(--art-marigold)" /><path d="M0 130h16l4 6h9l4-16h4" stroke="var(--art-brick)" strokeWidth="4" /><path d="M14 128q-2-12 4-14l8 8" stroke="var(--art-neel)" strokeWidth="6" /><circle cx="19" cy="107" r="4.6" fill="var(--art-ink)" /><circle cx="6" cy="138" r="5" fill="var(--art-ink)" /><circle cx="32" cy="138" r="5" fill="var(--art-ink)" /></g>
      </svg>
      <span className="st-stars" />
      <svg className="st-birds" viewBox="0 0 60 24" fill="none" stroke="var(--art-ink)" strokeWidth="1.8" strokeLinecap="round"><path d="M4 12q5-6 8 0 4-6 8 0M30 6q4-5 7 0 3-5 7 0M38 18q4-5 7 0 3-5 7 0" /></svg>
    </div>
  );
}
