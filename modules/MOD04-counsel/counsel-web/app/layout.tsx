import type { Metadata, Viewport } from "next";
import localFont from "next/font/local";
import "./globals.css";
import { Providers } from "./providers";
import { Shell } from "@/components/Shell";
import ForKhatriBar from "@/components/ForKhatriBar";
import "./fkbar.css";

// The font files are kept here, not fetched from Google while building: Google's answers changed
// (25 Dec 2026) and could stop every build. An Indian script's file is loaded only when a page shows it.
const fraunces = localFont({
  src: "./fonts/fraunces.woff2",
  weight: "100 900",
  adjustFontFallback: "Times New Roman",
  variable: "--font-fraunces",
  display: "swap",
});
const anekLatin = localFont({
  src: "./fonts/anek-latin.woff2",
  weight: "100 800",
  variable: "--font-anek-latin",
  display: "swap",
});
const anekDevanagari = localFont({
  src: "./fonts/anek-devanagari.woff2",
  weight: "100 800",
  declarations: [{ prop: "unicode-range", value: "U+0900-097F, U+1CD0-1CF9, U+200C-200D, U+20A8, U+20B9, U+20F0, U+25CC, U+A830-A839, U+A8E0-A8FF" }],
  preload: false,
  adjustFontFallback: false,
  variable: "--font-anek-devanagari",
  display: "swap",
});
const anekTelugu = localFont({
  src: "./fonts/anek-telugu.woff2",
  weight: "100 800",
  declarations: [{ prop: "unicode-range", value: "U+0951-0952, U+0964-0965, U+0C00-0C7F, U+1CDA, U+1CF2, U+200C-200D, U+25CC" }],
  preload: false,
  adjustFontFallback: false,
  variable: "--font-anek-telugu",
  display: "swap",
});
// Marathi is written in Devanagari and uses Anek Devanagari above.
const anekKannada = localFont({
  src: "./fonts/anek-kannada.woff2",
  weight: "100 800",
  declarations: [{ prop: "unicode-range", value: "U+0951-0952, U+0964-0965, U+0C80-0CFF, U+1CD0, U+1CD2-1CD3, U+1CDA, U+1CF2, U+1CF4, U+200C-200D, U+25CC, U+A830-A835" }],
  preload: false,
  adjustFontFallback: false,
  variable: "--font-anek-kannada",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Counsel · ForKhatri",
  description: "Find someone who knows what you need. Book their time. Have a productive conversation.",
};
export const viewport: Viewport = { themeColor: "#f5f0e8", width: "device-width", initialScale: 1, viewportFit: "cover" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className={`${fraunces.variable} ${anekLatin.variable} ${anekDevanagari.variable} ${anekTelugu.variable} ${anekKannada.variable}`}>
        <Providers>
          <ForKhatriBar />
          <Shell>{children}</Shell>
        </Providers>
      </body>
    </html>
  );
}
