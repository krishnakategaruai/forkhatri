// The person looking for work: bag on the shoulder, walking the bazaar. Legs and
// arms swing from the hip and shoulder (art-2026-12.css); data-walk="false" or
// reduced motion leaves them standing.
export default function Walker(p: { x?: number; y?: number; width?: number; height?: number; className?: string }) {
  return (
    <svg viewBox="0 0 72 132" fill="none" stroke="var(--art-ink)" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" {...p}>
      <g className="wk-body">
        <g className="wk-arm wk-back"><path d="M35 48q-3 14 1 26" stroke="var(--art-ink)" strokeWidth="11" /><path d="M35 48q-3 14 1 20" stroke="var(--art-marigold-deep)" strokeWidth="7" /><path d="M36 71v3" stroke="var(--art-skin)" strokeWidth="6.4" /></g>
        <g className="wk-leg wk-back"><path d="M35 80q2 18-2 42" stroke="var(--art-ink)" strokeWidth="14" /><path d="M35 80q2 18-2 40" stroke="var(--art-denim-deep)" strokeWidth="9.4" /><path d="M28 119h13q6 1 6 7H28z" fill="var(--art-ink)" /></g>
        <g className="wk-leg wk-front"><path d="M37 80q3 18 0 42" stroke="var(--art-ink)" strokeWidth="14" /><path d="M37 80q3 18 0 40" stroke="var(--art-denim)" strokeWidth="9.4" /><path d="M31 119h13q6 1 6 7H31z" fill="var(--art-brick)" /></g>
        <path d="M27 44q9-6 19 0l3 41q-13 5-25 0z" fill="var(--art-marigold)" />
        <path d="M31 40l12 0-1 6q-5 4-10 0z" fill="var(--art-skin)" />
        <path d="M26 24q0-13 13-13t12 13l2 5-3 1q0 11-9 12-14 0-15-18z" fill="var(--art-skin)" /><path d="M25 30Q19 8 38 7q15-1 14 11-8 3-14 0-3 6-6 6l-1 7z" fill="var(--art-ink)" />
        <circle cx="46.5" cy="25" r="1.5" fill="var(--art-ink)" stroke="none" /><path className="wk-smile" d="M44 33q3 1.6 5-.6" strokeWidth="1.8" />
        <path d="M45 44L21 74" strokeWidth="4" stroke="var(--art-wood)" /><path d="M8 70h22v20H12q-4 0-4-4z" fill="var(--art-brick)" /><path d="M8 77h22" strokeWidth="1.8" />
        <g className="wk-arm wk-front"><path d="M39 49q3 13 1 27" stroke="var(--art-ink)" strokeWidth="11" /><path d="M39 49q3 13 1 20" stroke="var(--art-marigold)" strokeWidth="7" /><path d="M40 72v4" stroke="var(--art-skin)" strokeWidth="6.4" /></g>
      </g>
    </svg>
  );
}
