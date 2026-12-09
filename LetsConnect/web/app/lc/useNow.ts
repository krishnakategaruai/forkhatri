"use client";

import { useSyncExternalStore } from "react";

// One shared minute clock. Null on the server and first paint, so a server
// clock never disagrees with the reader's.
let now: Date | null = null;
const listeners = new Set<() => void>();
let timer: ReturnType<typeof setInterval> | null = null;

function subscribe(fn: () => void) {
  listeners.add(fn);
  now ??= new Date();
  timer ??= setInterval(() => {
    now = new Date();
    listeners.forEach((l) => l());
  }, 20_000);
  return () => {
    listeners.delete(fn);
    if (!listeners.size && timer) {
      clearInterval(timer);
      timer = null;
      now = null;
    }
  };
}

export function useNow(): Date | null {
  return useSyncExternalStore(subscribe, () => now, () => null);
}
