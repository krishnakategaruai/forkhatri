// [IMP38 — Refactor C] Embeddable LetsConnect surfaces. See README.md.
//
//   <LetsConnectEmbedProvider sdk={createLetsConnectSdk({...})} language="hi">
//     <OpportunityDetailPanel opportunityId={id} />
//   </LetsConnectEmbedProvider>
export { default as LetsConnectEmbedProvider } from "./LetsConnectEmbedProvider";
export type { LetsConnectEmbedProviderProps } from "./LetsConnectEmbedProvider";
export { default as OpportunityDetailPanel } from "./OpportunityDetailPanel";
export type { OpportunityDetailPanelProps } from "./OpportunityDetailPanel";
export { default as OpportunityCard } from "@/app/components/opportunity/OpportunityCard";
export type { OpportunityCardItem, OpportunityCardVariant } from "@/app/components/opportunity/OpportunityCard";
export { default as ProfileRecommendations, ProfileRecommendationsView } from "@/app/components/ProfileRecommendations";

// Building blocks for hosts that compose their own surfaces.
export { default as OpportunityDetailView } from "@/app/components/opportunity/OpportunityDetailView";
export { useOpportunityDetailController } from "@/app/components/opportunity/useOpportunityDetailController";
export * from "@/app/hooks";
export { HostProvider, useHost, useRoutes, standaloneHost, defaultRoutes, letsconnectInbox } from "@/app/host";
export type { HostConfig, LetsConnectRoutes, NotificationSource } from "@/app/host";
export { LetsConnectSdkProvider, useSdk } from "@/lib/sdk/react";
export {
  createLetsConnectSdk,
  devHeaderAuth,
  cookieSessionAuth,
  bearerTokenAuth,
  anonymousAuth,
  ApiError,
} from "@/lib/sdk";
export type { LetsConnectSdk, AuthStrategy } from "@/lib/sdk";
