// [Cross-cutting] Root layout — mounts the design system fonts, the
// floating CommandHub (replaces the bottom tab bar), the dev member
// switcher, and (per the product-owner's standing multilingual rule) the
// i18n provider + language switcher — English/Hindi/Telugu, reachable from
// every screen without a sign-in form. No login/signup UI here or anywhere
// else in this module — FR50.
//
// [Typography 2026-09-29 (premium)] Owner: "see the fonts also… i wanted
// this to be a premium website for vyapar, but this looks ugly." Noto Sans
// (chosen only for script coverage) is replaced by Ek Type's Anek: one
// family whose Latin, Devanagari and Telugu were drawn together (Google
// Design, "Design for Many"), so the Hindi and Telugu screens look as
// designed as the English one instead of falling back. Variable weight
// 100–800 in one file per script; Latin is preloaded, the Indic files are
// declared with unicode-range and fetched only when their script is on
// screen (a budget Android on English pays for one font, not three).
// references/design-language-2026-09-29.md, "Typography 2026-09-29".
// Traces to: FR42 (i18n typography), FR44/FR50 (no auth screens), Design
// direction, product-owner i18n rule (2026-09-15, not a numbered FR)
import type { Metadata } from "next";
import { cookies } from "next/headers";
import localFont from "next/font/local";
import "./globals.css";
// [FE2] contact, packages, filters, contracts, badges, Hire/Find work menu
import "./styles/fe2.css";
// [FE1] composer, response composers, applicants board, voice input, picker
import "./hiring.css";
// [Design language 2026-09-29] the 2026 language on every shared class; loaded last so it wins
import "./styles/language-2026.css";
import "./styles/discover-2026.css";
// [2026-09-30] filter dropdown bar + panels (portalled to <body>), cards, Businesses, top-bar host link
import "./styles/filters-2026.css";
// Screen stylesheets load globally so a component rendered on any page (or portalled into body) is never unstyled.
import "./styles/deals-2026.css";
import "./styles/account-2026.css";
// [Trust pack 2026-09-30] scam shield, paid on time, close the loop, restrictions, council registrations
import "./styles/trust-2026.css";
// [Voice interview 2026-09-30] the guided voice conversation and its entry card
import "./styles/voice-2026.css";
// [Recommendations 2026-09-30] card "…" menu, Not interested sheet, undo toast, "What Vyapar learned about you"
import "./styles/reco-2026.css";
import "./styles/polish-2026.css";
import "./styles/motion-2026.css";
// [Neel Ledger 2026-12-20] type roles, money colour, ledger cards, stamp, welcome shutter. Loaded last.
import "./styles/ledger-2026.css";
// [Motion 2026-12-21] key moments: Back slide, pull to refresh, credits added, hired, empty states, save.
import "./styles/moments-2026.css";
// [Sweep 2026-12-22] one icon language, sentence links, ledger empty states, press on rows. Loaded last.
import "./styles/sweep-2026-12.css";
import "./styles/clear-2026-12.css";
import "./styles/art-2026-12.css";
// Last: one shape per kind of thing (work, people, words)
import "./styles/shapes-2026-12.css";
import "./styles/columns-2026-12.css";
import CommandHub from "./components/CommandHub";
import RecoToast from "./components/reco/RecoToast";
import WelcomeFilm from "./components/start/WelcomeFilm";
import AppTopBar from "./components/nav/AppTopBar";
import { I18nProvider } from "@/lib/i18n/provider";
import { DEFAULT_LANGUAGE, LANGUAGE_COOKIE, isSupported } from "@/lib/i18n/languages";
// [IMP38 — Refactor C] The host adapter owns the platform-specific shell
// pieces (account control, bell source, brand, platform link); the layout
// only decides WHERE they go. NEXT_PUBLIC_VYAPAR_HOST selects the host.
import { HostProvider } from "./host/HostProvider";
import { hostMetadata } from "./host/meta";
import { DISPLAY_BOOT_SCRIPT } from "@/lib/display";
import { WELCOME_BOOT_SCRIPT } from "@/lib/welcome";
import { PRESS_BOOT_SCRIPT } from "@/lib/press";
import ForKhatriBar from "./components/ForKhatriBar";
import "./fkbar.css";

// Weight axis only (no width axis): keeps each file small for the budget
// Android that is our baseline. Display contrast comes from weight and
// tracking (globals.css type tokens), not from a second axis.
// The font files are kept here, not fetched from Google while building: Google's answers changed
// (25 Dec 2026) and could stop every build. An Indian script's file is loaded only when a page shows it.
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
  variable: "--font-anek-deva",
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
// [2026-10-06] Kannada from the same Anek family (Marathi uses Anek Devanagari above).
const anekKannada = localFont({
  src: "./fonts/anek-kannada.woff2",
  weight: "100 800",
  declarations: [{ prop: "unicode-range", value: "U+0951-0952, U+0964-0965, U+0C80-0CFF, U+1CD0, U+1CD2-1CD3, U+1CDA, U+1CF2, U+1CF4, U+200C-200D, U+25CC, U+A830-A835" }],
  preload: false,
  adjustFontFallback: false,
  variable: "--font-anek-kannada",
  display: "swap",
});
// [Neel Ledger 2026-12-20] design-direction-2027.md §3.4. The width axis is
// Anek's unused premium lever: wide for signs and page titles, narrow for
// money. The full variable Latin file with wdth is 104 KB against 45 KB
// today (+59 KB, over the report's 40 KB limit), so we self-host the two
// static Google Fonts instances instead (latin subset, ~20 KB each, OFL —
// app/fonts/README.md). Latin only: Indian scripts fall through to their
// own Anek faces at normal width, as the report requires. Not preloaded;
// fetched only when a wide or narrow role is on screen.
const anekWide = localFont({ src: "./fonts/anek-latin-wide-700-latin.woff2", weight: "700", display: "swap", preload: false, variable: "--font-anek-wide" });
const anekNarrow = localFont({ src: "./fonts/anek-latin-narrow-600-latin.woff2", weight: "600", display: "swap", preload: false, variable: "--font-anek-narrow" });

export const metadata: Metadata = {
  title: hostMetadata.title,
  description: hostMetadata.description,
};

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  // [Critique N10] Render the first paint in the person's language: the
  // provider keeps this cookie in step with their choice.
  const saved = (await cookies()).get(LANGUAGE_COOKIE)?.value;
  const language = isSupported(saved) ? saved : DEFAULT_LANGUAGE;
  return (
    <html lang={language} className={`${anekLatin.variable} ${anekDevanagari.variable} ${anekTelugu.variable} ${anekKannada.variable} ${anekWide.variable} ${anekNarrow.variable}`} suppressHydrationWarning>
      <head>
        {/* Text size and high contrast before first paint (lib/display.ts). */}
        <script dangerouslySetInnerHTML={{ __html: DISPLAY_BOOT_SCRIPT }} />
        {/* Press feedback on iPhone (lib/press.ts). */}
        <script dangerouslySetInnerHTML={{ __html: PRESS_BOOT_SCRIPT }} />
        {/* First-open welcome story (lib/welcome.ts). */}
        <script dangerouslySetInnerHTML={{ __html: WELCOME_BOOT_SCRIPT }} />
      </head>
      <body>
        <ForKhatriBar />
        <HostProvider>
        <I18nProvider initialLanguage={language}>
          {/* [Design language 2026-09-29] One real header replaces the
              floating language / Hire / alerts / account pills and the
              scrim behind them: wordmark, Hire / Find work, the search
              pill, language & display, bell, avatar (right-most). The
              lesson of the old overlap bug still holds — every control
              lives in ONE flex row, none guesses another's width. */}
          <AppTopBar />
          {children}
          <CommandHub />
          {/* [Recommendations] the one Undo toast for card feedback, on every screen */}
          <RecoToast />
          {/* First open on this device: a walk down the bazaar (lib/welcome.ts). */}
          <WelcomeFilm />
        </I18nProvider>
        </HostProvider>
      </body>
    </html>
  );
}
