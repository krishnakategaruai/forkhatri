// [IMP38 — Refactor C] LetsConnect's own screen URLs as the standalone web app
// serves them. Hosts that mount LetsConnect elsewhere override these.
import type { NotificationSource, LetsConnectRoutes } from "./types";
import type { LetsConnectSdk } from "@/lib/sdk";

export const defaultRoutes: LetsConnectRoutes = {
  home: "/",
  opportunity: (id) => `/opportunities/${id}`,
  listing: (id) => `/listings/${id}`,
  enquireOpportunity: (id) => `/enquiries/new?opportunity_id=${id}`,
  enquireListing: (id) => `/enquiries/new?listing_id=${id}`,
  enquiry: (id) => `/enquiries/${id}`,
  boost: (kind, id) => `/boost/${kind}/${id}`,
  workspace: (listingId) => `/workspace/${listingId}`,
  proposePartnership: (listingId) => `/partnerships/new?listing_id=${listingId}`,
  partnership: (id) => `/partnerships/${id}`,
  feedSection: (key) => `/opportunities/section/${key}`,
  businesses: (query) => (query !== undefined ? `/businesses?${query}` : "/businesses"),
  post: "/post",
  newListing: "/listings/new",
  myListings: "/listings/mine",
};

/** LetsConnect's own in-app inbox — the bell source both shipped hosts use. */
export function letsconnectInbox(sdk: LetsConnectSdk): NotificationSource {
  return {
    unreadCount: async () => (await sdk.notifications.unreadCount()).count,
    list: () => sdk.notifications.list(),
    markAllRead: async () => {
      await sdk.notifications.markAllRead();
    },
  };
}
