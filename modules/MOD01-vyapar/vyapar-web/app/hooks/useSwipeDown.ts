"use client";

// Swipe a bottom sheet down to close it (gestures skill): the sheet follows
// the finger 1:1 from its header, closes when pulled past a quarter of its
// height or flicked down quickly, and springs back otherwise. Only the header
// is the handle, so scrolling inside the sheet is never hijacked. Pulling up
// is resisted (rubber band) instead of moving the sheet off its edge.
import { useEffect, type RefObject } from "react";

export function useSwipeDown(sheet: RefObject<HTMLElement | null>, handle: RefObject<HTMLElement | null>, onClose: () => void, enabled = true) {
  useEffect(() => {
    const el = sheet.current;
    const grip = handle.current;
    if (!enabled || !el || !grip) return;
    let startY = 0;
    let lastY = 0;
    let lastT = 0;
    let velocity = 0;
    let dragging = false;

    const down = (e: PointerEvent) => {
      if (e.pointerType === "mouse" && e.button !== 0) return;
      if ((e.target as HTMLElement).closest("button, a, input, select, textarea")) return;
      dragging = true;
      startY = lastY = e.clientY;
      lastT = e.timeStamp;
      velocity = 0;
      el.style.transition = "none";
      grip.setPointerCapture(e.pointerId);
    };
    const move = (e: PointerEvent) => {
      if (!dragging) return;
      const dy = e.clientY - startY;
      const dt = Math.max(1, e.timeStamp - lastT);
      velocity = (e.clientY - lastY) / dt;
      lastY = e.clientY;
      lastT = e.timeStamp;
      const y = dy > 0 ? dy : -Math.sqrt(-dy) * 2;
      el.style.transform = `translateY(${y}px)`;
    };
    const up = (e: PointerEvent) => {
      if (!dragging) return;
      dragging = false;
      if (grip.hasPointerCapture(e.pointerId)) grip.releasePointerCapture(e.pointerId);
      const dy = e.clientY - startY;
      const close = dy > el.offsetHeight * 0.25 || (dy > 24 && velocity > 0.5);
      el.style.transition = "transform 240ms cubic-bezier(0.2, 0.8, 0.2, 1)";
      if (close) {
        el.style.transform = "translateY(100%)";
        window.setTimeout(onClose, 200);
      } else {
        el.style.transform = "";
      }
    };

    grip.addEventListener("pointerdown", down);
    grip.addEventListener("pointermove", move);
    grip.addEventListener("pointerup", up);
    grip.addEventListener("pointercancel", up);
    return () => {
      grip.removeEventListener("pointerdown", down);
      grip.removeEventListener("pointermove", move);
      grip.removeEventListener("pointerup", up);
      grip.removeEventListener("pointercancel", up);
    };
  }, [sheet, handle, onClose, enabled]);
}
