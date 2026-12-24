"use client";

// How many things wait for this member's answer: one shared number behind the
// Activity tab's badge and the "Needs you" card, so the two always agree.
// Read again when the member changes screen, at most every 15 seconds.
import { useEffect, useSyncExternalStore } from "react";
import { usePathname } from "next/navigation";
import type { ActivityWaiting } from "@/lib/sdk";
import { useSdk } from "@/lib/sdk/react";

let value: ActivityWaiting | null = null;
let readAt = 0;
const listeners = new Set<() => void>();

export function setWaiting(next: ActivityWaiting) {
  value = next;
  readAt = Date.now();
  listeners.forEach((l) => l());
}

const subscribe = (l: () => void) => {
  listeners.add(l);
  return () => void listeners.delete(l);
};

export function useWaiting(): ActivityWaiting | null {
  const sdk = useSdk();
  const pathname = usePathname();
  useEffect(() => {
    // The Activity screen reads the same numbers with its lists.
    if (pathname === "/activity" || pathname.startsWith("/first-run") || Date.now() - readAt < 15_000) return;
    readAt = Date.now();
    sdk.activity.waiting().then(setWaiting).catch(() => { /* no badge is better than a wrong one */ });
  }, [sdk, pathname]);
  return useSyncExternalStore(subscribe, () => value, () => null);
}
