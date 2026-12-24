"use client";

// The main button of a form. It is never grey because something is missing:
// it stays alive, and tapping it says in words what is still needed, right
// under it (and to a screen reader). It rests only while the request is on its
// way. This replaces the disabled button with a reason printed under it, which
// read as broken before the person had done anything wrong.
import { useId, useState, type ButtonHTMLAttributes } from "react";
import { Info } from "lucide-react";

export default function GoButton({ why, onClick, children, ...rest }: ButtonHTMLAttributes<HTMLButtonElement> & {
  /** What is still missing, in the person's words; empty when ready. */
  why: string | null | undefined | false;
}) {
  const id = useId();
  // Counts taps, so a second tap plays the nudge again.
  const [asked, setAsked] = useState(0);
  const show = !!why && asked > 0;
  return (
    <>
      <button type="button" {...rest} aria-describedby={show ? id : undefined} onClick={(e) => (why ? setAsked((n) => n + 1) : (setAsked(0), onClick?.(e)))}>
        {children}
      </button>
      {show && (
        <p key={asked} id={id} className="vy-why" role="alert">
          <Info size={16} strokeWidth={2} aria-hidden="true" />
          <span>{why}</span>
        </p>
      )}
    </>
  );
}
