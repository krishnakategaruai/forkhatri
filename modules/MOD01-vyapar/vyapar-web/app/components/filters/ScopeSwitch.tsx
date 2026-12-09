"use client";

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
  return (
    <div className="vy-segmented" role="group" aria-label={label}>
      {options.map((o) => (
        <button key={o.value} type="button" aria-pressed={o.value === value} onClick={() => o.value !== value && onChange(o.value)}>
          {o.label}
        </button>
      ))}
    </div>
  );
}
