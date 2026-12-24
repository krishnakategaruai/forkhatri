"use client";

// [TR055] Activity screen — the member's Saved, Responded, Shared, Posted,
// Recently viewed and Completed items grouped by state (FR55), plus the
// "To review" / "Partnerships" groups (FR27/FR26) and, from FE2, contracts
// and saved searches.
// [IMP38 — Refactor C] Only the route: the useActivity data hook (SDK,
// re-fetched on a live language switch) and <ActivityView>.
//
// Traces to: FR55, TR055, FR22-FR24
import { useEffect } from "react";
import Screen from "@/app/components/Screen";
import { SkeletonGrid } from "@/app/components/States";
import ActivityView from "@/app/components/activity/ActivityView";
import { setWaiting } from "@/app/hooks/waiting";
import { useActivity } from "@/app/hooks/engagement";
import ActivityExtras, { useActivityExtras } from "@/app/components/activity/ActivityExtras";
import "@/app/styles/account-2026.css";

export default function ActivityPage() {
  const { data } = useActivity();
  const extras = useActivityExtras();
  useEffect(() => { if (data) setWaiting(data.waiting); }, [data]);
  // "/activity#saved" from another screen: the lists arrive after the page does.
  const ready = !!data;
  useEffect(() => { if (ready && location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView(); }, [ready]);

  if (!data)
    return (
      <Screen width="wide">
        <div className="vy-skeleton" style={{ height: 40, width: 220, maxWidth: "60%" }} aria-hidden="true" />
        <SkeletonGrid count={4} grid={false} />
      </Screen>
    );

  return (
    <Screen width="wide">
      <ActivityView data={data} contracts={extras.contracts} extrasSlot={extras.hasSearches ? <ActivityExtras extras={extras} /> : undefined} />
    </Screen>
  );
}
