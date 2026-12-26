import type { Metadata, Viewport } from 'next';
import localFont from 'next/font/local';
import { BASE_PATH } from '@/lib/platform';
import './globals.css';
import './sindoor.css';
import './home.css';
import './royal.css';
import './editorial.css';
import OutageGate from '@/components/OutageGate';
import AppShell from '@/components/AppShell';
import MangalySplash from '@/components/MangalySplash';
import ScreenGuard from '@/components/ScreenGuard';
import ViewerWatermark from '@/components/ViewerWatermark';
import { I18nProvider } from '@/lib/i18n/provider';
import ForKhatriBar from "@/components/ForKhatriBar";
import "./fkbar.css";

/* Typography (DEC-V1-030, revised 2026-09-25: the owner found the earlier
 * serif pairing not classy, and asked for "minimalist, modern").
 *
 * Instrument Serif + Instrument Sans are a pair drawn to work together: a
 * slim, high-contrast editorial serif for names and headings — set large and
 * at its single regular weight, the way modern premium brands do — and a
 * clean, contemporary sans for everything that must be read quickly. Hindi
 * and Telugu headings keep a matching serif register (Noto Serif), and their
 * body text a clear Noto Sans. */
// The font files are kept here, not fetched from Google while building: Google's answers changed
// (25 Dec 2026) and could stop every build. An Indian script's file is loaded only when a page shows it.
const displayLatin = localFont({
  src: [
    { path: './fonts/instrument-serif.woff2', weight: '400', style: 'normal' },
    { path: './fonts/instrument-serif-italic.woff2', weight: '400', style: 'italic' },
  ],
  adjustFontFallback: 'Times New Roman',
  variable: '--font-display',
  display: 'swap',
});
const displayDevanagari = localFont({
  src: './fonts/noto-serif-devanagari.woff2',
  weight: '100 900',
  declarations: [{ prop: 'unicode-range', value: 'U+0900-097F, U+1CD0-1CF9, U+200C-200D, U+20A8, U+20B9, U+20F0, U+25CC, U+A830-A839, U+A8E0-A8FF' }],
  preload: false,
  adjustFontFallback: false,
  variable: '--font-display-devanagari',
  display: 'swap',
});
const displayTelugu = localFont({
  src: './fonts/noto-serif-telugu.woff2',
  weight: '100 900',
  declarations: [{ prop: 'unicode-range', value: 'U+0951-0952, U+0964-0965, U+0C00-0C7F, U+1CDA, U+1CF2, U+200C-200D, U+25CC' }],
  preload: false,
  adjustFontFallback: false,
  variable: '--font-display-telugu',
  display: 'swap',
});
const bodyDevanagari = localFont({
  src: './fonts/noto-sans-devanagari.woff2',
  weight: '100 900',
  declarations: [{ prop: 'unicode-range', value: 'U+0900-097F, U+1CD0-1CF9, U+200C-200D, U+20A8, U+20B9, U+20F0, U+25CC, U+A830-A839, U+A8E0-A8FF' }],
  preload: false,
  adjustFontFallback: false,
  variable: '--font-body-devanagari',
  display: 'swap',
});
const bodyTelugu = localFont({
  src: './fonts/noto-sans-telugu.woff2',
  weight: '100 900',
  declarations: [{ prop: 'unicode-range', value: 'U+0951-0952, U+0964-0965, U+0C00-0C7F, U+1CDA, U+1CF2, U+200C-200D, U+25CC' }],
  preload: false,
  adjustFontFallback: false,
  variable: '--font-body-telugu',
  display: 'swap',
});
/* [Owner, 2026-10-06] Kannada gets the same pairing (Noto Serif headings,
 * Noto Sans body). Marathi is Devanagari and uses the Devanagari fonts above.
 * Not preloaded: only a Kannada reader's page asks for these files. */
const displayKannada = localFont({
  src: './fonts/noto-serif-kannada.woff2',
  weight: '100 900',
  declarations: [{ prop: 'unicode-range', value: 'U+0951-0952, U+0964-0965, U+0C80-0CFF, U+1CD0, U+1CD2-1CD3, U+1CDA, U+1CF2, U+1CF4, U+200C-200D, U+25CC, U+A830-A835' }],
  preload: false,
  adjustFontFallback: false,
  variable: '--font-display-kannada',
  display: 'swap',
});
const bodyKannada = localFont({
  src: './fonts/noto-sans-kannada.woff2',
  weight: '100 900',
  declarations: [{ prop: 'unicode-range', value: 'U+0951-0952, U+0964-0965, U+0C80-0CFF, U+1CD0, U+1CD2-1CD3, U+1CDA, U+1CF2, U+1CF4, U+200C-200D, U+25CC, U+A830-A835' }],
  preload: false,
  adjustFontFallback: false,
  variable: '--font-body-kannada',
  display: 'swap',
});
const bodyFont = localFont({
  src: './fonts/instrument-sans.woff2',
  weight: '400 700',
  variable: '--font-body',
  display: 'swap',
});

export const metadata: Metadata = {
  title: 'Mangalya',
  description:
    'Mangalya — a family-involved, evidence-based matrimonial search. Part of ForKhatri.',
};

// Mobile-first: lock the layout viewport and respect device safe areas. The
// browser chrome takes the page colour of each theme (turmeric cream by day,
// kumkum night after dark).
export const viewport: Viewport = {
  width: 'device-width',
  initialScale: 1,
  viewportFit: 'cover',
  themeColor: [
    { media: '(prefers-color-scheme: light)', color: '#fff4d2' },
    { media: '(prefers-color-scheme: dark)', color: '#1a0708' },
  ],
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  // suppressHydrationWarning below is scoped to this element's own
  // attributes only (React does not suppress mismatches in descendants) —
  // needed because the inline script further down intentionally sets
  // `data-theme` on the client before hydration, which the server-rendered
  // markup can never predict (it doesn't know the visitor's saved
  // preference). This is the documented fix for exactly this pattern, not a
  // blanket suppression: https://nextjs.org/docs/messages/react-hydration-error
  return (
    <html
      lang="en"
      className={`${displayLatin.variable} ${displayDevanagari.variable} ${displayTelugu.variable} ${bodyDevanagari.variable} ${bodyTelugu.variable} ${displayKannada.variable} ${bodyKannada.variable} ${bodyFont.variable}`}
      style={{ ['--brand-mark-url' as string]: `url('${BASE_PATH}/art/mangaly-mark.png')` }}
      suppressHydrationWarning
    >
      <body>
        {/* Sets `data-theme` before hydration/paint so a saved Light/Dark
            choice never flashes the wrong theme first — `lib/theme.ts`'s
            `applyTheme()` does the same write later for a live in-session
            change, this is only for the very first paint. 'system' stores
            no attribute, matching `applyTheme()`'s own convention. The same
            script marks a first visit in this tab so the splash can paint
            before hydration instead of flashing the page underneath. */}
        <script
          dangerouslySetInnerHTML={{
            __html:
              "try{var t=localStorage.getItem('mangaly.theme');if(t==='light'||t==='dark'){document.documentElement.setAttribute('data-theme',t);}}catch(e){}try{var z=localStorage.getItem('mangaly.textSize');if(z==='larger'||z==='largest'){document.documentElement.setAttribute('data-text-size',z);}}catch(e){}try{if(!sessionStorage.getItem('mangaly.splash')&&!matchMedia('(prefers-reduced-motion: reduce)').matches){document.documentElement.setAttribute('data-splash','1');}}catch(e){}" +
              // [D17] A saved (or device) language other than English: set it on
              // <html> and keep the page hidden until lib/i18n/provider.tsx has
              // applied it, so the server's English never shows first. A 2.5 s
              // safety net reveals the page even if the app fails to start.
              "try{var d=document.documentElement,l=null,g=localStorage.getItem('mangaly.language');if(['en','hi','te','mr','kn'].indexOf(g)>=0){l=g;}else{var n=(navigator.language||'').split('-')[0];if(['en','hi','te','mr','kn'].indexOf(n)>=0){l=n;}}if(l&&l!=='en'){d.lang=l;d.setAttribute('data-i18n-pending','1');setTimeout(function(){d.removeAttribute('data-i18n-pending');},2500);}}catch(e){}",
          }}
        />
        <I18nProvider>
          <MangalySplash />
          <ScreenGuard />
          <ViewerWatermark />
          {/* AppShell emits the responsive nav markup: a rail/sidebar at
              desktop widths, a floating bar below. */}
          <ForKhatriBar />
          <AppShell>
            {/* [ForKhatri TR15/TR16] One shared "can't reach Mangalya" retry state. */}
            <OutageGate>{children}</OutageGate>
          </AppShell>
        </I18nProvider>
      </body>
    </html>
  );
}
