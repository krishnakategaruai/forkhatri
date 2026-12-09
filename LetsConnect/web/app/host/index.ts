// [IMP38 — Refactor C] Host adapter public surface.
export { HostProvider, useHost, useRoutes, selectHost } from "./HostProvider";
export { standaloneHost } from "./standalone";
export { defaultRoutes, letsconnectInbox } from "./routes";
export type { HostConfig, HostId, NotificationSource, LetsConnectRoutes } from "./types";
