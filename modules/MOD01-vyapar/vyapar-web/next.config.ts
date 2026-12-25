import type { NextConfig } from "next";

// Set only when every ForKhatri app shares one address (deploy/vercel/README.md);
// unset in development, so `next dev` on :3011 behaves exactly as before.
const basePath = process.env.NEXT_PUBLIC_BASE_PATH?.replace(/\/+$/, "") || undefined;

const nextConfig: NextConfig = {
  basePath,
  poweredByHeader: false,
  // [FE2, coordinator] the dev "N" indicator floated over page content in
  // phone screenshots; the dev overlay for errors still works without it.
  devIndicators: false,
  // No other site may show ForKhatri inside its own page, and only what this app uses is allowed.
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Content-Security-Policy", value: "frame-ancestors 'none'; object-src 'none'; base-uri 'self'" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "Permissions-Policy", value: "camera=(self), microphone=(self), geolocation=(self), display-capture=(), payment=(self)" },
        ],
      },
      // Pictures and fonts that ship with the app: kept for a day, then checked in the background.
      { source: "/assets/:path*", headers: [{ key: "Cache-Control", value: "public, max-age=86400, stale-while-revalidate=2592000" }] },
    ];
  },
  // [FE2] Next 16 holds a lockfile inside the build directory, so a second
  // `next dev` on the same project (a private checker next to the owner's
  // server on 3011) needs its own directory. Unset = the default ".next".
  // It must stay inside the project (see the distDir docs).
  ...(process.env.VYAPAR_WEB_DIST_DIR ? { distDir: process.env.VYAPAR_WEB_DIST_DIR } : {}),
  // TUNNEL_DEV_ORIGIN is set by `npm run dev:tunnel` (scripts/tunnel.mjs) to
  // that run's actual Cloudflare Quick Tunnel hostname — never hardcoded,
  // since `next dev` otherwise rejects requests whose Host isn't localhost.
  allowedDevOrigins: process.env.TUNNEL_DEV_ORIGIN ? [process.env.TUNNEL_DEV_ORIGIN] : [],
  // While tunnelling, identity and this module's own API are proxied through
  // this app's own origin: two different tunnel hostnames are two different
  // sites, so a session cookie from a direct cross-site call never comes
  // back on the next request. Destination is always plain localhost.
  ...(process.env.TUNNEL_DEV_ORIGIN
    ? {
        async rewrites() {
          return [
            { source: "/tunnel-proxy/identity/:path*", destination: "http://localhost:8100/:path*" },
            { source: "/tunnel-proxy/api/:path*", destination: "http://localhost:8011/:path*" },
          ];
        },
      }
    : {}),
};

export default nextConfig;
