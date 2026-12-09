import type { NextConfig } from "next";

const apiBehindWeb = process.env.LC_API_PROXY;

const nextConfig: NextConfig = {
  devIndicators: false,
  // a second build next to a running dev server needs its own folder
  ...(process.env.LC_DIST_DIR ? { distDir: process.env.LC_DIST_DIR } : {}),
  // Tunnel mode (scripts/tunnel.mjs): the API is served from the web app's own
  // address, so one public link is enough and the sign-in cookie works. Only
  // the public paths are passed on, never /internal or /docs.
  ...(apiBehindWeb
    ? {
        rewrites: async () => [
          { source: "/v1/:path*", destination: `${apiBehindWeb}/v1/:path*` },
          { source: "/uploads/:path*", destination: `${apiBehindWeb}/uploads/:path*` },
        ],
      }
    : {}),
};

export default nextConfig;
