"use client";

// An embedding app can pass its own `host`; otherwise LetsConnect runs as itself.
import { createContext, useContext } from "react";
import type { HostConfig, LetsConnectRoutes } from "./types";
import { standaloneHost } from "./standalone";

export function selectHost(): HostConfig {
  return standaloneHost;
}

const HostContext = createContext<HostConfig | null>(null);

export function HostProvider({ host, children }: { host?: HostConfig; children: React.ReactNode }) {
  return <HostContext.Provider value={host ?? selectHost()}>{children}</HostContext.Provider>;
}

export function useHost(): HostConfig {
  return useContext(HostContext) ?? selectHost();
}

export function useRoutes(): LetsConnectRoutes {
  return useHost().routes;
}
