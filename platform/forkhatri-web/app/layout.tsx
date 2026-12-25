import type { Metadata, Viewport } from "next";
import localFont from "next/font/local";
import { SPLASH_BOOT_SCRIPT, SPLASH_IMAGE } from "@/lib/splash-script";
import { THEME_BOOT_SCRIPT, THEME_COLORS } from "@/lib/theme-script";
import "./globals.css";
import "./arrival.css";
import "./hub.css";
import "./splash.css";

// Latin UI face + a variable display face, with Noto faces that render
// Devanagari (Hindi, Marathi), Telugu and Kannada properly. The browser picks
// per glyph from the stack.
// The font files are kept here, not fetched from Google while building: Google's answers changed
// (25 Dec 2026) and could stop every build. An Indian script's file is loaded only when a page shows it.
const geist = localFont({
  src: "./fonts/geist.woff2",
  weight: "100 900",
  variable: "--font-geist",
  display: "swap",
});
const sora = localFont({
  src: "./fonts/sora.woff2",
  weight: "100 800",
  variable: "--font-sora",
  display: "swap",
});
const devanagari = localFont({
  src: "./fonts/noto-sans-devanagari.woff2",
  weight: "100 900",
  declarations: [{ prop: "unicode-range", value: "U+0900-097F, U+1CD0-1CF9, U+200C-200D, U+20A8, U+20B9, U+20F0, U+25CC, U+A830-A839, U+A8E0-A8FF" }],
  preload: false,
  adjustFontFallback: false,
  variable: "--font-deva",
  display: "swap",
});
const telugu = localFont({
  src: "./fonts/noto-sans-telugu.woff2",
  weight: "100 900",
  declarations: [{ prop: "unicode-range", value: "U+0951-0952, U+0964-0965, U+0C00-0C7F, U+1CDA, U+1CF2, U+200C-200D, U+25CC" }],
  preload: false,
  adjustFontFallback: false,
  variable: "--font-telugu",
  display: "swap",
});
const kannada = localFont({
  src: "./fonts/noto-sans-kannada.woff2",
  weight: "100 900",
  declarations: [{ prop: "unicode-range", value: "U+0951-0952, U+0964-0965, U+0C80-0CFF, U+1CD0, U+1CD2-1CD3, U+1CDA, U+1CF2, U+1CF4, U+200C-200D, U+25CC, U+A830-A835" }],
  preload: false,
  adjustFontFallback: false,
  variable: "--font-kannada",
  display: "swap",
});

export const metadata: Metadata = {
  title: "ForKhatri",
  description: "One trusted ForKhatri account for your community, opportunities, support and growth.",
  applicationName: "ForKhatri",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  colorScheme: "light dark",
  // System default; an explicit Appearance choice rewrites both tags on the client (lib/theme.ts).
  themeColor: [
    { media: "(prefers-color-scheme: dark)", color: THEME_COLORS.dark },
    { media: "(prefers-color-scheme: light)", color: THEME_COLORS.light },
  ],
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    // `lang` is updated on the client once the member's language is known.
    <html lang="en" suppressHydrationWarning className={`${geist.variable} ${sora.variable} ${devanagari.variable} ${telugu.variable} ${kannada.variable}`}>
      <head>
        {/* Sets data-theme before first paint so a reload never flashes the wrong appearance. */}
        <script dangerouslySetInnerHTML={{ __html: THEME_BOOT_SCRIPT }} />
        {/* Hides the first-load splash before paint when this tab has already seen it. */}
        <script dangerouslySetInnerHTML={{ __html: SPLASH_BOOT_SCRIPT }} />
        <link rel="preload" as="image" type="image/webp" href={SPLASH_IMAGE.src} fetchPriority="high" />
      </head>
      <body>{children}</body>
    </html>
  );
}
