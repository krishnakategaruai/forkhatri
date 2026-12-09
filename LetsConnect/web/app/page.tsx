"use client";

// Home. The address holds the filters (shareable, reloadable); the screen is
// app/lc/Browse.tsx. Someone who has not answered the three start questions
// goes there first, unless they arrived with a search.
import { use, useEffect, useMemo } from "react";
import { useRouter } from "next/navigation";
import { useTranslation } from "react-i18next";
import type { FeedFilterValues, ResultsResponse } from "@/lib/sdk";
import { useSdk } from "@/lib/sdk/react";
import Browse from "@/app/lc/Browse";
import { filtersFromQuery, filtersToQuery, toFeedParams, type FeedQuery } from "@/app/components/discover/feedFilters";
import { useFirstRunState } from "@/app/hooks/opportunities";
import { useResource } from "@/app/hooks/useResource";
import { FEED_CHANGED_EVENT } from "@/app/components/reco/feedbackStore";
// [Start flow 2026-10, decision 12] results first: the outcome line and the
// one-question completion card sit on Discover, never on a screen of their own.
import StartOutcomeCard from "@/app/components/start/StartOutcomeCard";
import { useMyProfile } from "@/app/components/account/useMyProfile";
import "@/app/styles/start-2026.css";

export default function HomePage({ searchParams }: { searchParams: Promise<FeedQuery> }) {
  const query = use(searchParams);
  const router = useRouter();
  const sdk = useSdk();
  const { t } = useTranslation(["explore"]);
  const queryKey = JSON.stringify(query);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const filters = useMemo(() => filtersFromQuery(query), [queryKey]);
  const firstRun = useFirstRunState();
  const state = firstRun.data;
  // [Start flow 2026-10, decision 1] a member with a trade or a post is never
  // sent to the start; the server says so through `needs_start`.
  const needsStart = !!state && (state.needs_start ?? !state.done);
  const ready = !!state && !needsStart;
  const welcome = (query as Record<string, string | undefined>).welcome;
  const draftReason = (query as Record<string, string | undefined>).draft ?? null;
  const me = useMyProfile();
  const results = useResource<ResultsResponse>(() => sdk.feed.results(toFeedParams(filters)), [queryKey, sdk], { enabled: ready });

  // "Not interested" and Undo change what belongs in the list.
  const refresh = results.refresh;
  useEffect(() => {
    const onChanged = () => void refresh();
    window.addEventListener(FEED_CHANGED_EVENT, onChanged);
    return () => window.removeEventListener(FEED_CHANGED_EVENT, onChanged);
  }, [refresh]);

  // [TR044 → start flow 2026-10] A member who has not done the 3-question
  // start goes there first — unless the hub sent a search (?q=), which is
  // honoured straight away (decision 1).
  useEffect(() => {
    if (needsStart && !filters.q) router.replace("/first-run");
  }, [needsStart, filters.q, router]);

  function setFilters(next: FeedFilterValues) {
    const qs = filtersToQuery(next);
    router.replace(qs ? `/?${qs}` : "/", { scroll: false });
  }

  const skillLabels = new Map((results.data?.facets.skills ?? []).map((s) => [s.value, s.label ?? s.value]));
  const skillLabel = (slug: string) => skillLabels.get(slug) ?? slug.replace(/_/g, " ");
  const searchName =
    [
      filters.q ? `“${filters.q}”` : null,
      ...(filters.types ?? []).map((x) => t(`explore:type.${x}`)),
      ...(filters.skills ?? []).map(skillLabel),
      filters.radius_km ? t("explore:filters.withinKm", { km: filters.radius_km }) : null,
    ]
      .filter(Boolean)
      .join(" · ") || t("explore:saved.defaultName");

  return (
    <Browse
      filters={filters}
      results={results.data ?? null}
      failed={!!((firstRun.error && !state) || results.error)}
      searchName={searchName}
      onChange={setFilters}
      onRetry={() => void (state ? results.refresh() : firstRun.refresh())}
      aside={
        ready && (welcome === "work" || welcome === "visible") ? (
          <StartOutcomeCard kind={welcome} me={me.data} live={!draftReason} blocked={draftReason} skillLabel={skillLabel} />
        ) : null
      }
    />
  );
}
