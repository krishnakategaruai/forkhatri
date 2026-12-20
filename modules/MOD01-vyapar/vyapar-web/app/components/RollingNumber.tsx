// [Motion 2026-12] Digits roll into place like a meter (pay, credits left,
// counts), so a number that appears or changes is noticed. Works on any
// text: only the digits roll, everything else is plain. Screen readers get
// the plain text once; the rolling copy is hidden from them. The roll is
// CSS (@starting-style for the first appearance, a transition on change),
// so where that is unsupported, or under reduced motion, the number simply
// shows. Each digit's own hidden copy keeps the width and the baseline, so
// nothing around it moves.
const DIGITS = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"];

export default function RollingNumber({ text }: { text: string }) {
  let n = 0;
  return (
    <>
      <span className="vy-visually-hidden">{text}</span>
      <span className="vy-roll" aria-hidden="true">
        {Array.from(text).map((ch, i) => {
          if (ch < "0" || ch > "9") return <span key={i}>{ch}</span>;
          const delay = Math.min(n++, 8) * 40;
          return (
            <span key={i} className="vy-roll-col" style={{ ["--d" as string]: ch, ["--delay" as string]: `${delay}ms` }}>
              <span className="vy-roll-final">{ch}</span>
              <span className="vy-roll-strip">
                {DIGITS.map((d) => (
                  <span key={d}>{d}</span>
                ))}
              </span>
            </span>
          );
        })}
      </span>
    </>
  );
}
