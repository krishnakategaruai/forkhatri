import type { NextConfig } from "next";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8014";
// Server-side hop to the API while tunnelling (set by scripts/tunnel.mjs); the public base otherwise.
const API_SERVER_BASE = process.env.COUNSEL_API_INTERNAL_URL || API_BASE;

// Set only when every ForKhatri app shares one address (deploy/vercel/README.md).
const basePath = process.env.NEXT_PUBLIC_BASE_PATH?.replace(/\/+$/, "") || undefined;

const nextConfig: NextConfig = {
  basePath,
  poweredByHeader: false,
  devIndicators: false,
  allowedDevOrigins: process.env.TUNNEL_DEV_ORIGIN ? [process.env.TUNNEL_DEV_ORIGIN] : [],
  // The room needs this page's own camera, microphone and screen; nothing else does, and no other site may frame us.
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Content-Security-Policy", value: "frame-ancestors 'none'; object-src 'none'; base-uri 'self'" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "Permissions-Policy", value: "camera=(self), microphone=(self), display-capture=(self), geolocation=(self), payment=(self)" },
        ],
      },
    ];
  },
  async rewrites() {
    return process.env.TUNNEL_DEV_ORIGIN
      ? [
          { source: "/tunnel-proxy/identity/:path*", destination: "http://localhost:8100/:path*" },
          { source: "/tunnel-proxy/api/:path*", destination: `${API_SERVER_BASE}/:path*` },
        ]
      : [];
  },
};

export default nextConfig;
