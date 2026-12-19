/* The Milavn mark (owner, 2026-12-19): an M made of two people who walk up and join hands, in the
 * ForKhatri sunrise colours (saffron, rose, gold). `MilavnWordmark` follows the M with "ilavn" so it reads
 * Milavn. With `animate`, the two people meet and the name slides in once (milavn.css §13); Reduce motion
 * shows the finished mark. The colours come from CSS variables so light and dark themes stay readable. */

export function MilavnMark({ size = 40, animate = false, label }: { size?: number; animate?: boolean; label?: string }) {
  return (
    <svg
      className={`mm${animate ? ' mm--play' : ''}`}
      width={size}
      height={size}
      viewBox="0 0 64 64"
      role={label ? 'img' : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
    >
      <g className="mm__l">
        <circle cx="20" cy="17" r="6" className="mm__head" />
        <path d="M10 54 V36 C10 29 14 26 20 26 C25 26 29 29 32 34" fill="none" className="mm__left" strokeWidth="6.5" strokeLinecap="round" />
      </g>
      <g className="mm__r">
        <circle cx="44" cy="17" r="6" className="mm__head" />
        <path d="M54 54 V36 C54 29 50 26 44 26 C39 26 35 29 32 34" fill="none" className="mm__right" strokeWidth="6.5" strokeLinecap="round" />
      </g>
    </svg>
  );
}

export function MilavnWordmark({ height = 40, animate = false, label = 'Milavn' }: { height?: number; animate?: boolean; label?: string }) {
  return (
    <span className={`mw${animate ? ' mw--play' : ''}`} role="img" aria-label={label} style={{ ['--mw-h' as string]: `${height}px` }}>
      <MilavnMark size={height} animate={animate} />
      <span className="mw__word" aria-hidden="true">ilavn</span>
    </span>
  );
}
