"use client";

import { useId } from "react";
import { motion, useReducedMotion } from "motion/react";

// [Owner, 2026-12-09: "first a user can see what are for them, not all, until
// they explicitly select"] The one explicit choice between "for you" and
// everything, the same on Discover and Businesses.
export default function ScopeSwitch<T extends string>({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: T;
  options: { value: T; label: string }[];
  onChange: (next: T) => void;
}) {
  // The selected pill slides to the tapped choice instead of jumping, so the
  // switch reads as one control with two positions.
  const id = useId();
  const reduce = useReducedMotion();
  return (
    <div className="vy-segmented vy-segmented-slide" role="group" aria-label={label}>
      {options.map((o) => (
        <button key={o.value} type="button" aria-pressed={o.value === value} onClick={() => o.value !== value && onChange(o.value)}>
          {o.value === value && (
            <motion.span
              layoutId={`vy-seg-${id}`}
              className="vy-segmented-pill"
              aria-hidden="true"
              transition={reduce ? { duration: 0 } : { type: "spring", stiffness: 520, damping: 40 }}
            />
          )}
          <span className="vy-segmented-label">{o.label}</span>
        </button>
      ))}
    </div>
  );
}
