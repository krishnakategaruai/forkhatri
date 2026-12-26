import type { Metadata, Viewport } from 'next';
import localFont from 'next/font/local';
import './globals.css';
import './milavn.css';
import './polish-2026-12.css';
import './system.css';
import AppChrome from '@/components/AppChrome';
import { IdentityProvider } from '@/lib/identity';
import { I18nProvider } from '@/lib/i18n/provider';
import { THEME_BOOT_SCRIPT } from '@/lib/theme';
import ForKhatriBar from "@/components/ForKhatriBar";
import "./fkbar.css";

// ForKhatri theme type (same faces as the hub, platform/forkhatri-web/app/layout.tsx): Geist for UI,
// Sora for display, Noto Sans for Hindi/Marathi (Devanagari), Telugu and Kannada. milavn.css maps them.
// The files live in app/fonts (SIL Open Font License): with next/font/google, a server that could not reach Google
// when it started silently showed Arial instead. Indian scripts load only when their letters are on the page.
const geist = localFont({ src: './fonts/geist.woff2', weight: '100 900', variable: '--font-geist', display: 'swap' });
const sora = localFont({ src: './fonts/sora.woff2', weight: '100 800', variable: '--font-sora', display: 'swap' });
const deva = localFont({ src: './fonts/noto-devanagari.woff2', weight: '100 900', variable: '--font-deva', display: 'swap', preload: false, adjustFontFallback: false, declarations: [{ prop: 'unicode-range', value: 'U+0900-097F, U+1CD0-1CF9, U+200C-200D, U+20A8, U+20B9, U+20F0, U+25CC, U+A830-A839, U+A8E0-A8FF' }] });
const telugu = localFont({ src: './fonts/noto-telugu.woff2', weight: '100 900', variable: '--font-telugu', display: 'swap', preload: false, adjustFontFallback: false, declarations: [{ prop: 'unicode-range', value: 'U+0951-0952, U+0964-0965, U+0C00-0C7F, U+1CDA, U+1CF2, U+200C-200D, U+25CC' }] });
const kannada = localFont({ src: './fonts/noto-kannada.woff2', weight: '100 900', variable: '--font-kannada', display: 'swap', preload: false, adjustFontFallback: false, declarations: [{ prop: 'unicode-range', value: 'U+0951-0952, U+0964-0965, U+0C80-0CFF, U+1CD0, U+1CD2-1CD3, U+1CDA, U+1CF2, U+1CF4, U+200C-200D, U+25CC, U+A830-A835' }] });

// Three poster faces (also Open Font License), for the posters Milavn makes: lib/posterArt.ts chooses by what the event is.
const anton = localFont({ src: './fonts/anton.woff2', weight: '400', variable: '--font-anton', display: 'swap', preload: false });
const gloock = localFont({ src: './fonts/gloock.woff2', weight: '400', variable: '--font-gloock', display: 'swap', preload: false });
const bricolage = localFont({ src: './fonts/bricolage.woff2', weight: '200 800', variable: '--font-bricolage', display: 'swap', preload: false });

export const metadata: Metadata = {
  title: 'Milavn',
  description: 'Milavn — what’s happening around you. Real-world activities, circles and people near you. Part of ForKhatri.',
};

export const viewport: Viewport = {
  width: 'device-width',
  initialScale: 1,
  viewportFit: 'cover',
  themeColor: [
    { media: '(prefers-color-scheme: light)', color: '#FAFAF8' },
    { media: '(prefers-color-scheme: dark)', color: '#0C0C0D' },
  ],
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={`${geist.variable} ${sora.variable} ${deva.variable} ${telugu.variable} ${kannada.variable} ${anton.variable} ${gloock.variable} ${bricolage.variable}`} suppressHydrationWarning>
      <head>
        {/* Appearance (UX17) is resolved before first paint; set after hydration, the launch screen flashed light, then dark. */}
        <script dangerouslySetInnerHTML={{ __html: THEME_BOOT_SCRIPT }} />
      </head>
      <body>
        <I18nProvider>
          <IdentityProvider>
            <ForKhatriBar />
            <AppChrome>{children}</AppChrome>
          </IdentityProvider>
        </I18nProvider>
      </body>
    </html>
  );
}
