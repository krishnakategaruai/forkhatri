// [Motion 2026-12] A small ring of sparks that flies out once around a
// success mark ("Applied", "Your post is live"). Decorative only: hidden
// from screen readers, and gone entirely under reduced motion (CSS in
// styles/motion-2026.css). Place it inside a positioned element.
const ANGLES = [0, 45, 90, 135, 180, 225, 270, 315];

export default function SparkBurst() {
  return (
    <span className="vy-burst" aria-hidden="true">
      {ANGLES.map((a, i) => (
        <i key={a} style={{ ["--r" as string]: `${a}deg`, ["--d" as string]: i % 2 ? "22px" : "28px" }} />
      ))}
    </span>
  );
}
