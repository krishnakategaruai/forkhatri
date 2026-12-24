/** A short burst when something good happens. Decoration only, and still under reduced motion. */
export function Confetti() {
  return (
    <span className="confetti" aria-hidden>
      {Array.from({ length: 26 }).map((_, i) => (
        <i key={i} style={{ "--x": `${((i * 37) % 100) - 50}`, "--r": `${(i * 83) % 360}deg`, "--h": `${60 + ((i * 29) % 90)}px`, animationDelay: `${(i % 7) * 0.04}s` } as React.CSSProperties} />
      ))}
    </span>
  );
}
