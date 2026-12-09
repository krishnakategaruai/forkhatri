// Root layout: fonts, the shared stylesheets with LetsConnect's own look last,
// and the account gate that owns the shell (app/lc/).
import type { Metadata } from "next";
import { cookies } from "next/headers";
import { Schibsted_Grotesk, Anek_Devanagari, Anek_Telugu, Anek_Kannada } from "next/font/google";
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
// [Recommendations 2026-09-30] card "…" menu, Not interested sheet, undo toast, "What LetsConnect learned about you"
import "./styles/reco-2026.css";
import "./lc/lc.css";
import AccountGate from "./lc/AccountGate";
import RecoToast from "./components/reco/RecoToast";
import { I18nProvider } from "@/lib/i18n/provider";
import { DEFAULT_LANGUAGE, LANGUAGE_COOKIE, isSupported } from "@/lib/i18n/languages";
// [IMP38 — Refactor C] The host adapter owns the platform-specific shell
// pieces (account control, bell source, brand, platform link); the layout
// only decides WHERE they go. NEXT_PUBLIC_LETSCONNECT_HOST selects the host.
import { HostProvider } from "./host/HostProvider";
import { hostMetadata } from "./host/meta";
import { DISPLAY_BOOT_SCRIPT } from "@/lib/display";

const latin = Schibsted_Grotesk({ subsets: ["latin", "latin-ext"], display: "swap", variable: "--font-lc" });
// Indian scripts are fetched only when they are on screen.
const anekDevanagari = Anek_Devanagari({ subsets: ["devanagari"], display: "swap", preload: false, variable: "--font-anek-deva" });
const anekTelugu = Anek_Telugu({ subsets: ["telugu"], display: "swap", preload: false, variable: "--font-anek-telugu" });
// [2026-10-06] Kannada from the same Anek family (Marathi uses Anek Devanagari above).
const anekKannada = Anek_Kannada({ subsets: ["kannada"], display: "swap", preload: false, variable: "--font-anek-kannada" });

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
    <html lang={language} className={`${latin.variable} ${anekDevanagari.variable} ${anekTelugu.variable} ${anekKannada.variable}`} suppressHydrationWarning>
      <head>
        {/* Text size and high contrast before first paint (lib/display.ts). */}
        <script dangerouslySetInnerHTML={{ __html: DISPLAY_BOOT_SCRIPT }} />
      </head>
      <body>
        <HostProvider>
        <I18nProvider initialLanguage={language}>
          <AccountGate>{children}</AccountGate>
          {/* [Recommendations] the one Undo toast for card feedback, on every screen */}
          <RecoToast />
        </I18nProvider>
        </HostProvider>
      </body>
    </html>
  );
}
