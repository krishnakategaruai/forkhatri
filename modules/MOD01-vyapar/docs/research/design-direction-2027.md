# Vyapar design direction 2027: "Neel Ledger"

**Date:** 20 December 2026 · **Status:** Research and recommendation, for the owner to read. No Vyapar code was changed.
**Question:** What should Vyapar look, read and move like so it feels premium, Indian and its own, and not like a generic AI-made app?
**Read with:** `app/globals.css` (today's tokens), `references/palette-2026-09-29.md`, `DESIGN-ENHANCEMENT.md`, the KKAI Booking research `KKAI/docs/booking/04-UX/research/ui-direction-2027.md`.

---

## 1. The direction in one paragraph

**Neel Ledger.** Vyapar should look like a well-kept Indian shop ledger brought into 2027: warm paper, dark ink type, ruled hairlines, confident numbers, and one blue the colour of a rubber-stamp pad and a ballpoint receipt (Neel). It moves like the real objects of a shop: a **shutter rolls up** when you first arrive, a **stamp presses** when something becomes official (post live, hired, credits added), a **receipt slides out** when you send something. Type does the heavy lifting: Anek, used with its width axis, wide and bold for signs, narrow for money. Everyday screens stay calm and fast; only rare moments get a show. This keeps what the owner already approved (paper, ink, Neel, no glass, no gradients) and gives it a story nobody else in Indian jobs apps has.

Why a metaphor at all: "premium" without a story becomes the generic look (Inter, purple gradient, glass cards). A ledger, a stamp and a shutter are things every Khatri shop owner and every young worker has seen. They make the motion and the shapes mean something.

---

## 2. Evidence summary

Facts from sources are marked **Source**. My reading is marked **Interpretation**.

| Topic | Source fact | Interpretation for Vyapar | Strength |
|---|---|---|---|
| Anek | **Source:** Anek is a variable family by Ek Type for nine Indian scripts plus Latin, with weight and width axes ([GitHub](https://github.com/EkType/Anek)). Google Fonts lists wght 100–800 and wdth 75–125 for Anek Latin, Devanagari, Telugu and Kannada ([Google Fonts](https://fonts.google.com/variablefonts?vfaxis=wdth)). The README says the boldest weights are the most expressive ("sharp terminals and tapered joineries"), condensed styles use "capsular forms", and middle styles have "quiet confidence" | Keep Anek. Today Vyapar uses only its weight axis. The width axis is the unused premium lever | Strong |
| Next.js fonts | **Source:** next/font loads only the weight axis by default; other axes are asked for with `axes` ([Next.js docs](https://nextjs.org/docs/app/api-reference/components/font)) | Ask for `wdth` on Anek Latin only; keep Indic files small | Strong |
| Indic text | **Source:** W3C says conjuncts must not be split by letter-spacing or justification; browsers still mishandle vowel signs ([W3C Devanagari gap](https://www.w3.org/TR/deva-gap), [ILREQ](https://www.w3.org/TR/ilreq)) | Never apply negative tracking to Devanagari, Telugu, Kannada. Vyapar already sets tracking 0 in `language-2026.css`; keep it | Strong on the rule; my tracking values are interpretation |
| Expressive design works | **Source:** Google: 46 studies, 18,000+ people. Key elements spotted up to 4x faster; people 45+ matched younger users; bigger buttons and a secondary colour on Send helped. Removing labels and breaking standard patterns hurt ([Google Design](https://design.google/library/expressive-material-design-google-research), [CHI 2026 paper](https://research.google/pubs/usability-hasnt-peaked-exploring-how-expressive-design-overcomes-the-usability-plateau/)) | Be bold in size, weight and shape on the one main action. Never remove text labels or invent new gestures | Strong, but Google studying its own system |
| Springs | **Source:** Material 3 Expressive uses springs, split into spatial (position, size) and effects (colour, opacity; never overshoot). Reported Compose values: standard spatial damping 0.9 with stiffness 1400/700/300; expressive spatial 0.6/800, 0.8/380, 0.8/200; effects damping 1, stiffness 3800/1600/800 ([Material Palette](https://www.materialpalette.com/motion), [Setproduct](https://www.setproduct.com/blog/material-3-expressive-guide)). Apple: "when you're not sure, use a spring with bounce 0" ([WWDC23 Animate with springs](https://developer.apple.com/videos/play/wwdc2023/10158/)) | Vyapar's current spring (320/30, about damping ratio 0.88) is already right for daily use. Add one bouncier "reward" spring for rare moments only | Medium (values come from community readings of Google's code, not the official page) |
| Delight placement | **Source:** Family wallet's "Delight-Impact Curve": the rarer a feature is used, the more delight it can carry; frequent actions get a light touch. Also "we fly instead of teleport", shared elements, text that morphs ("Continue" into "Confirm") ([Benji Taylor, Family Values](https://benji.org/family-values)) | Big motion only on first open, post live, hired, credits added. Discover, scrolling and filters stay quiet | Strong (primary source), but one company's philosophy |
| Speed | **Source:** Emil Kowalski's rules: UI motion under 300 ms; ease-out by default; no motion on actions done 100+ times a day; strong custom curve `cubic-bezier(0.23, 1, 0.32, 1)` ([emilkowalski/skills](https://github.com/emilkowalski/skills/blob/main/skills/emil-design-eng/SKILL.md)). Rauno Freiberg: animations must be interruptible; removing motion from a frequent tool made it feel faster ([Invisible Details](https://rauno.me/craft/interaction-design)) | Daily motion 100–300 ms, always interruptible. Keyboard and search actions instant | Medium (expert judgement, not studies) |
| Small details | **Source:** Jakub Krehel: `text-wrap: balance` for titles and `pretty` for paragraphs; concentric radius (outer = inner + padding); tabular numbers; icons swap with opacity, scale and blur; exits subtler than entries; layered hairline shadows instead of borders, e.g. `0 0 0 1px rgba(0,0,0,.06), 0 1px 2px -1px rgba(0,0,0,.06), 0 2px 4px rgba(0,0,0,.04)` ([Jakub Krehel](https://jakub.kr/writing/details-that-make-interfaces-feel-better)) | Adopt all of these; they are cheap and invisible until missing | Medium |
| Welcome animations | **Source:** Duolingo lets people do a real exercise before sign-up; its motion is small and constant ([onboarding examples](https://www.aicssanimations.com/guides/onboarding-animation-examples)). Revolut's welcome screens use short looping 3D objects ([60fps.design](https://60fps.design/shots/revolut-welcome-3d-phone-animation)). Airbnb's 2025 redesign added a "dimensional, animated" interface with 3D icons ([Airbnb newsroom](https://news.airbnb.com/airbnb-2025-summer-release)). Android: splash length should come from real loading, no artificial timers ([Android splash](https://developer.android.com/develop/ui/views/launch/splash-screen), [UXPin](https://www.uxpin.com/studio/blog/splash-screen/)) | Welcome motion must play while the app loads, never add waiting, and lead straight into a real task | Medium (teardowns and vendor pages) |
| Web haptics | **Source:** iOS Safari never shipped `navigator.vibrate`. A hidden `<input type="checkbox" switch>` gave haptics from iOS 17.4; reports say iOS 26.5 limits it to real user taps ([DEV](https://dev.to/wingo-ui/web-vibration-api-haptic-feedback-on-android-and-iphone-32bk), [Firtman on X](https://x.com/firt/status/2028807962295230776)). Android Chrome supports `navigator.vibrate`, muted by Battery Saver | Use short vibration on Android for 3 moments only. On iPhone rely on visual "press" feedback. Do not depend on hacks | Medium (iOS 26.5 claim unconfirmed by Apple) |
| Sound | **Source:** Material: "Building silence into a UI design is just as important as knowing when to apply sound" ([Material sound](https://m2.material.io/design/sound/applying-sound-to-ui.html)); web sound should be easy to turn off, often off by default ([Awwwards](https://www.awwwards.com/being-smart-with-sound.html)) | No sound in Vyapar for now | Medium |
| Colour trends | **Source:** Pantone 2026 was Cloud Dancer (a white); 2027 is Aqua Splash, a blue-green, described as a return to bold colour ([Pantone](https://www.pantone.com/articles/press-releases/pantone-announces-color-of-the-year-2027-aqua-splash), [Smithsonian](https://www.smithsonianmag.com/smart-news/pantone-2027-color-of-the-year-aqua-splash-a-blue-green-blast-from-the-past-180989969/)) | Vyapar's warm paper already sits on the Cloud Dancer trend, and its peacock teal is a close cousin of Aqua Splash. Neither is a reason to change the brand | Strong fact; weak as a reason to design |
| Indian apps | **Source:** CRED's NeoPOP: dark, rigid zero-radius shapes, Cirka serif headings, bright accents ([UX Planet](https://uxplanet.org/thoughts-on-creds-ui-revamp-apr-2022-6d2b4dcfcfc6)). PhonePe kept its purple and warmed it so it would not drift blue ([The Hard Copy](https://thehardcopy.co/phonepes-brand-identity-case-study/)). Instamart moved to blue in 2025; Swiggy's brandbook uses Gilroy ([Swiggy brandbook](https://www.swiggy.com/corporate/wp-content/uploads/2026/07/swiggy-brandbook.pdf), [People Matters](https://www.peoplematters.in/?p=45726)). Zepto's 2025 change was removing dark patterns, not a new look ([NewsBytes](https://www.newsbytesapp.com/news/business/zepto-overhauls-app-eliminates-deceptive-design/story)) | The winning Indian brands own one colour for years and change its shade with care. Vyapar should do the same with Neel. CRED's dark, sharp look is the opposite of what the owner wants | Medium; no 2025–26 design write-ups from Zepto, Swiggy or Rapido were found |
| Texture | **Source:** 2026 trend roundups name grain and paper texture as a reaction to over-polished, automated design ([Creative Bloq](https://www.creativebloq.com/design/graphic-design/texture-warmth-and-tactile-rebellion-the-big-graphic-design-trends-for-2026), [Screaming Frog](https://www.screamingfrog.co.uk/blog/design-trends-shaping-2026/)) | Use texture once, as a faint ruled-line pattern on the welcome and empty states. Not a full-screen noise layer | Weak (trend blogs, no measurements) |
| Older users | **Source:** Older adults prefer larger text, but readability drops past a point ([PMC review](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9376262/)); seniors who enlarge fonts hit broken layouts ([arXiv 2025](https://arxiv.org/html/2504.12690v1)) | Body 17 px stays. Test every screen at 200% system text. Never fix heights on text | Medium |
| Browser support | **Source:** Same-document View Transitions are Baseline since Firefox 144, October 2025 ([web.dev](https://web.dev/blog/same-document-view-transitions-are-now-baseline-newly-available)); CSS `linear()` easing is Baseline since December 2023 ([web-features](https://web-platform-dx.github.io/web-features-explorer/features/linear-easing)). Motion's `visualDuration` + `bounce` keep the velocity of an interrupted animation ([Motion docs](https://motion.dev/docs/spring)) | Springs can run in plain CSS through `linear()`, so CSS-only screens match Motion-driven ones | Strong |
| Why AI apps look cheap | **Source:** Buildercult (Nov 2026, from its description and chapters): premium apps pick a design genre (Quiet, Character, Atmosphere, Data, Loud); AI-built apps pick none. Method: study the winners in your category, find what they all do the same way, then add your own colour, character and voice in one design file. Cites 50 ms first impressions (Lindgaard 2006) and a preference for curves (Bar & Neta 2006) ([video](https://www.youtube.com/watch?v=w7k7Z-6Cg44)) | Vyapar's genre is **Quiet, with one Character**: calm ledger screens, and a stamp that gives it a personality. Indian job apps all look the same (white cards, blue or orange buttons, stock icons); the ledger story is the gap. This report is that one design file | Medium (one creator, sells a tool) |
| 2027 trend lists | **Source:** Proxima Forma's 16 trends and Web Design Lab's 8 trends (chapter titles verified) both name expressive or oversized type, brand-led or earthy colour, human touch / handmade imperfection, refined minimalism, and also Liquid Glass, neo-brutalism, 3D worlds and cinematic scroll ([Proxima Forma](https://www.youtube.com/watch?v=_o6CdZh3FD4), [Web Design Lab](https://www.youtube.com/watch?v=ysvJDTNVt2k)) | Take: expressive type (Anek width), brand-led colour (own Neel), human touch (ink-line drawings, ruled lines). Leave: glass, brutalism, 3D worlds, scroll storytelling (owner rules, budget phones, task app) | Weak (forecasts) |
| Basics | **Source:** Self-Made Web Designer: layout, colour and typography first; hierarchy over the F-pattern; contrast; 60-30-10 ([video](https://www.youtube.com/watch?v=1NTKwpAVcHg)) | Vyapar's split is about 70% paper, 25% ink and white cards, 5% Neel + Pay. Close to 60-30-10 in spirit; it is a check, not a target | Medium |

**Where evidence is weak:** Dribbble, Mobbin and X/Instagram trends. My searches found agency trend lists, not data. I could not find primary write-ups of Arc's or Threads' onboarding, or of 2025–26 redesigns at Zepto, Swiggy or Rapido. Treat anything "trending" in this report as taste, not proof.

---

## 3. Typography

### 3.1 Decision: keep Anek, use the whole family

**Source facts:** Anek has matched designs for Latin, Devanagari (Hindi and Marathi), Telugu and Kannada, with two axes: weight 100–800 and width 75–125. Its designers meant the extremes to be expressive and the middle to be quiet.

**Interpretation:** No other free family gives Vyapar's five languages one shared voice with a width axis. Noto was rejected as plain; Tiro is a serif and too literary for a work app. The problem today is not the font. It is that Vyapar uses Anek like any sans: one width, weights 400–700. The width axis is what makes it ours.

### 3.2 Roles

| Role | Where | Anek setting | Size (phone → desktop) | Leading | Tracking (Latin only) |
|---|---|---|---|---|---|
| **Sign** (hero) | Welcome, "Post is live", "Hired", empty-state titles | wght 760, **wdth 118** | 40 → 56 px | 1.0 | −0.025em |
| **Display** | Screen greeting, page titles | wght 700, wdth 108 | 30 → 44 px | 1.05 | −0.02em |
| **Title** | Card titles, sheet titles | wght 640, wdth 100 | 22 → 26 px | 1.18 | −0.012em |
| **Money** | Pay, rates, credits, counts | wght 660, **wdth 86**, `tabular-nums lining-nums` | 22 → 26 px | 1.1 | −0.01em |
| **Body** | Descriptions, forms | wght 420, wdth 100 | 17 px | 1.55 | 0 |
| **Label** | Buttons, chips, field labels | wght 600, wdth 100 | 15 px | 1.2 | +0.005em |
| **Small** | Meta lines (distance, time ago) | wght 500, wdth 96 | 13.5 px | 1.4 | +0.01em |
| **Overline** (Latin only) | Section kickers like "NEAR YOU" | wght 620, **wdth 122**, uppercase | 13.5 px | 1.2 | +0.07em |

Why these:
- **Wide for signs.** Indian shop signboards are wide and heavy. Wide bold Anek reads as "sign", not "app heading". It is our own look, without a second font.
- **Narrow for money.** `₹18,000 – ₹22,000 / month` fits on one line at 360 px in narrow figures. Fixed-width digits keep amounts lined up and stop numbers jumping as they change.
- **Middle for reading.** The README itself says the middle styles favour "clarity over personality". Body text should never be wide or narrow.
- **Weights in between** (420, 640, 660, 760) are free in a variable font and give finer contrast than 400/600/700.

### 3.3 Indian scripts

- Tracking is **always 0** in hi, mr, te, kn. Negative tracking can push vowel signs into conjuncts (W3C).
- **Width stays 100** for Indian scripts in every role. Narrow Telugu and Kannada letters get hard to read for older eyes. Signs get their weight from wght 720 instead.
- **Taller lines:** Devanagari body 1.65; Telugu and Kannada body 1.75; headings 1.25 (stacked vowel marks need room).
- **No uppercase overlines** (Indic scripts have no case). Use wght 620 at 13.5 px instead.
- **Size:** Indic body one step larger than Latin (18 px) because the visible letter height of Anek's Indic faces is smaller at the same size. Check on a phone before shipping.

### 3.4 Loading

```ts
// Only Latin carries the width axis. Indic files stay weight-only and are loaded on demand.
const anekLatin = Anek_Latin({ subsets: ["latin"], axes: ["wdth"], display: "swap", variable: "--font-anek-latin" });
```

- Measure the file size before and after. If Latin with `wdth` adds more than about 40 KB, use two static widths instead (86 and 118).
- Font settings in CSS: `font-variation-settings` is not needed; use `font-stretch: 118%` and `font-weight: 760`.

### 3.5 Type scale and rhythm

Six sizes on a phone, with clear jumps: **13.5 · 15 · 17 · 22 · 30 · 40 px** (ratio about 1.25–1.35). Desktop stretches the top three to 26 · 44 · 56 through today's `clamp()` tokens. Money shares the 22 px step with Title; it differs by width, colour and figures, not by a new size. Sign titles stay 1–5 words ("Post is live", "Suresh is hired").
Spacing rhythm: 4 px base. Space above a heading is about twice the space below it, so headings belong to what follows.
Also: `text-wrap: balance` on all headings, `text-wrap: pretty` on paragraphs (Krehel).

---

## 4. Colour

### 4.1 Decision: keep, refine, add one money colour

Keep the approved base (paper, ink, Neel). Don't go back to saffron, dark-first or "themed" looks. Two refinements and one addition:

1. **Neel deep** (`#1c2f8f`) for the "stamp": ink on light-blue stamp fills, and big Neel words in Sign type. Neel `#2b4acb` stays the action colour.
2. **Ruled line** (`#e3e1da`, today's hairline) gets a role: the ledger rule under section headers and in empty states. Same value, new use.
3. **Pay** (peacock teal, deepened to `#0b5c58`) marks money you earn or receive: pay on job cards, credits balance, "Paid". Today money is plain ink, and teal is only decoration. The Google study saw a second colour on the key action help people find it. Here the second colour marks the second most important fact: what it pays.

Why not a brighter or trendier accent: PhonePe and Swiggy show that Indian brands win by owning one colour for years. Aqua Splash (Pantone 2027) is close to our teal already. Success green must stay apart from Pay teal, so success always has a tick and a word.

### 4.2 Token table (light)

| Token | Hex | Use | Contrast |
|---|---|---|---|
| `--surface` (paper) | `#f6f5f1` | Page | — |
| `--surface-raised` (card) | `#ffffff` | Cards, sheets | — |
| `--text-primary` (ink) | `#1a1c24` | Headings, body | 15.6:1 on paper, 17.0:1 on card |
| `--text-secondary` | `#4b505c` | Meta | 7.4:1 on paper |
| `--text-tertiary` | `#5f6472` | Quiet meta | 5.4:1 on paper, 5.9:1 on card |
| `--brand` (Neel) | `#2b4acb` | Primary button, links, focus | white on Neel 7.1:1; Neel on paper 6.5:1 |
| `--brand-soft` | `#ebeffd` | Stamp fill, selected highlight | Neel on it 6.2:1 |
| **`--brand-deep`** (new) | `#1c2f8f` | Stamp ink, Sign-size Neel words | 9.9:1 on brand-soft, 10.4:1 on paper |
| **`--pay`** (new, from secondary) | `#0b5c58` | Pay amounts, credit balance | 7.2:1 on paper, 6.8:1 on pay-soft |
| `--pay-soft` (= secondary-soft) | `#e3f3f1` | Pay chip fill | — |
| `--success-text` | `#1b6f39` | "Hired", "Verified" (with tick) | 5.5:1 on success-soft |
| `--warning-text` | `#8a5100` | "Closing soon" (with clock) | 5.8:1 on warning-soft |
| `--danger-text` | `#b42318` | Errors | 5.8:1 on danger-soft |
| `--border-strong` | `#807c72` | Input and control edges | 3.8:1 on paper (UI needs 3:1) |
| `--rule` (= hairline) | `#e3e1da` | Ledger rules, dividers | 1.2:1, decorative only |

### 4.3 Dark theme

Keep today's blue-slate night (`#151821` canvas). It is not near-black and not themed. Add `--pay` dark = `#6fd0c7` (9.7:1 on canvas) and `--brand-deep` dark = `#c3ccff`. Dark theme follows the phone setting; nothing pushes people into it.

### 4.4 Rules

- One Neel fill per screen (the main action). Neel never on card titles.
- Pay colour only on money. Never on buttons.
- Every status = colour + icon + word.
- Run `node scripts/check-contrast.mjs` after any change (it already exists).

---

## 5. Motion system

### 5.1 Principles

1. **Fly, don't teleport** (Family). Things come from where you tapped and go back there.
2. **Daily is quiet, rare is rich** (Delight-Impact Curve). Search, scroll, filters: 0–200 ms, no bounce. Post live, hired, credits: up to 900 ms, one small overshoot.
3. **Always interruptible** (Rauno). A finger can catch any sheet or card mid-move.
4. **Objects from a shop.** Shutter (reveal from top), stamp (press and release), receipt (slide out and up). No floating blobs, no confetti rain, no mesh.
5. **Reduced motion is "less", not "nothing".** Keep fades and colour changes; drop travel, scale and overshoot.

### 5.2 Tokens

| Token | Value | Use |
|---|---|---|
| `--dur-instant` | 0 ms | Keyboard actions, typing in search, tab focus |
| `--dur-micro` | 100 ms | Press down, colour change on tap |
| `--dur-fast` | 160 ms | Chips, toggles, icon swaps, exits |
| `--dur-base` | 220 ms | Cards and lists entering, toasts |
| `--dur-page` | 280 ms | Page transitions (exit 160 ms, enter 220 ms after it) |
| `--dur-sheet` | spring `sheet` (about 300 ms felt) | Bottom sheets |
| `--dur-moment` | 600–900 ms | Stamp, hired, credits (rare only) |
| `--dur-welcome` | ≤ 1200 ms total, skippable | First open only |
| `--ease-out` | `cubic-bezier(0.23, 1, 0.32, 1)` | Default for entering and for system changes |
| `--ease-in-out` | `cubic-bezier(0.65, 0, 0.35, 1)` | Things moving while on screen (keep today's) |
| `--ease-exit` | `cubic-bezier(0.32, 0, 0.67, 0)` at 70% of enter time | Leaving only, short |
| `--stagger` | 35 ms per item, cap 280 ms | Lists (keep today's) |
| `--press-scale` | 0.97 (cards 0.985) | Press feedback |

**Springs** (Motion: `{ type: "spring", stiffness, damping, mass: 1 }`). Damping ratio in brackets. Settle time and overshoot computed by simulation.

| Spring | Stiffness / damping | Settles | Overshoot | Use |
|---|---|---|---|---|
| `snap` | 700 / 47.6 (0.9) | ≈ 280 ms | 0% | Press release, toggles, chip select (Material "standard fast-ish") |
| `default` | 380 / 33 (0.85) | ≈ 480 ms (feels ≈ 250 ms) | 0.5% | Cards, lists, shared elements. Today's 320/30 is equivalent; keep it |
| `sheet` | 220 / 29.7 (1.0) | ≈ 650 ms (feels ≈ 300 ms) | 0% | Sheets, page slides. Matches Apple "bounce 0" |
| `reward` | 380 / 23.4 (0.6) | ≈ 580 ms | 9% | Stamp, hired badge, credits counter. Rare moments only |

**CSS versions** for screens without Motion (paste into `transition-timing-function`):

```css
--spring-default: linear(0, 0.077, 0.218, 0.377, 0.527, 0.656, 0.76, 0.839, 0.897, 0.938, 0.966, 0.983, 0.994, 1, 1.004, 1.005, 1.004, 1.003, 1.002, 1.001, 1);  /* use with 480ms */
--spring-sheet:   linear(0, 0.072, 0.204, 0.349, 0.484, 0.6, 0.695, 0.77, 0.829, 0.873, 0.907, 0.932, 0.95, 0.964, 0.974, 0.981, 0.986, 0.99, 0.993, 0.996, 0.998, 1); /* 650ms */
--spring-reward:  linear(0, 0.104, 0.306, 0.532, 0.736, 0.894, 1.002, 1.064, 1.089, 1.089, 1.075, 1.055, 1.035, 1.018, 1.005, 0.997, 0.993, 0.992, 0.994, 0.997, 1); /* 580ms */
```

**Haptic stand-in:** on Android only, `navigator.vibrate(12)` on stamp moments (post live, hired, credits). Nowhere else. On iPhone, the press-scale and the stamp itself are the "feel".

---

## 6. Welcome animation concepts

Rules for all three: plays only on the **very first open** (stored per device). Runs **while** the app loads, never after. Tap anywhere skips to the end frame. Ends on the real first question ("What do you want to do today?"), not on a "Get started" screen. Text is translated keys in the member's language. Only `transform`, `opacity` and `clip-path`.

### Concept A: "Shutter up" (recommended for first open)

The morning shop shutter rolls up, and behind it is your Vyapar. Every Indian sees this daily. It says "open for business".

| Frame | Time | On screen | What moves, how |
|---|---|---|---|
| 1 | 0 ms | Full screen in ink `#1a1c24` with 9 faint horizontal slats (1 px lines, `#2f333d`, 48 px apart). Small "Vyapar" wordmark centred in paper colour, Sign type | Nothing. This is the first paint (no blank white flash) |
| 2 | 120 ms | Wordmark | Rises 6 px and fades from 0.6 to 1, 180 ms, `--ease-out` |
| 3 | 300 ms | Shutter | Lifts: `clip-path: inset(0 0 0 0)` → `inset(0 0 100% 0)`, 520 ms, `cubic-bezier(0.65, 0, 0.35, 1)`. Slats keep a 1 px gap so you read "metal shutter", not "curtain" |
| 4 | 300–820 ms | Revealed: paper screen with greeting "Namaste Venkatesh" (Display) and the three goal cards | Greeting fades up 8 px at 420 ms (220 ms). Goal cards rise 12 px, stagger 50 ms, from 520 ms, spring `default` |
| 5 | 820 ms | Shutter's bottom edge | A 2 px ink bar stays at the top for 140 ms then fades (the rolled shutter), then gone |
| 6 | ≈ 1000 ms | Settled. First goal card can be tapped from 520 ms onward | — |

Reduced motion: no shutter. Greeting and cards fade in together over 200 ms.
Cost: one div and CSS only. No images.

### Concept B: "The stamp"

Vyapar is a place where things become official: a job posted, a person hired. The welcome stamps your first page.

| Frame | Time | On screen | What moves, how |
|---|---|---|---|
| 1 | 0 ms | Paper `#f6f5f1`. One ruled line across the middle in `--rule` | Line draws left to right: `scaleX(0 → 1)`, origin left, 360 ms, `--ease-out` |
| 2 | 240 ms | Round stamp mark (Neel deep ring, 2 px) with "VYAPAR" in Overline type and the member's town in Small type ("Hyderabad") | Drops from `scale(1.18)`, opacity 0, to `scale(1)`, opacity 1, 200 ms, `--ease-out`. Rotation −4° to −2° |
| 3 | 440 ms | Impact | Stamp squashes to `scale(0.96)` for 60 ms, then spring `reward` back to 1. Fill `--brand-soft` blooms behind the ring, opacity 0 → 0.9 over 160 ms (the ink). Android: 12 ms vibrate |
| 4 | 640 ms | Stamp | Shrinks and moves to the top-left brand position (shared element), spring `sheet` |
| 5 | 700–1100 ms | Greeting and goal cards | Same entrance as Concept A, frame 4 |

Reduced motion: stamp appears already placed, no squash; cards fade.
Reuse: the same stamp is Vyapar's mark for "Post is live", "Hired", "Verified". The welcome teaches the symbol.

### Concept C: "Five scripts, one shop"

For members whose language isn't known yet, or as the language-step moment. Shows that Vyapar is equally theirs in every language. Only Anek can do this, which makes it hard to copy.

| Frame | Time | On screen | What moves, how |
|---|---|---|---|
| 1 | 0 ms | "Vyapar" in Sign type, Latin, wdth 75 (narrow) | Width grows 75 → 118 (`font-stretch`), 420 ms, `--ease-out`. The word stretches like a sign being painted wider |
| 2 | 420 ms | Below it, a one-line strip | "व्यापार" fades in (180 ms), holds 220 ms, cross-fades (no movement) to "వ్యాపారం", then "ವ್ಯಾಪಾರ", 400 ms each |
| 3 | 1220 ms | Strip | Becomes the language picker: five pills (English, हिन्दी, मराठी, తెలుగు, ಕನ್ನಡ), stagger 35 ms, spring `default` |
| 4 | after choice | Chosen pill | Grows into the page header (shared element), and the greeting appears in that language |

Reduced motion: wordmark at final width; picker shown at once.
Note: animating `font-stretch` re-lays text each frame. It is fine for one word at first open; never for lists. Indic words are cross-faded, never stretched.

**Recommendation:** A for first open of everyone with a known language. C only when the language is not yet set. B's stamp is built anyway as the key-moment symbol (section 7) and can replace A later if A feels too long in testing.

---

## 7. Key-moment storyboards

How often each is seen decides how much it moves.

### 7.1 Post a job → "Post is live" (rare, rich)

| Frame | Time | What happens |
|---|---|---|
| 1 | 0 ms | Tap "Post". Button presses to 0.97 (100 ms), label morphs "Post" → "Posting" (shared letters stay; new letters fade, 160 ms) |
| 2 | server time | Small progress line runs under the button (no spinner) |
| 3 | +0 ms on success | Form slides down 24 px and fades (160 ms, `--ease-exit`) |
| 4 | +120 ms | The job card, in its real Discover design, rises from the bottom like a receipt from a bill book: `translateY(40px)` → 0, spring `default` |
| 5 | +360 ms | Stamp "LIVE" (Neel deep ring) presses on the card's top-right corner: Concept B frames 2–3, scaled to 56 px. Android 12 ms vibrate |
| 6 | +700 ms | Under it: "Seen by people near Kukatpally" + two buttons ("Share on WhatsApp", "View post"). Fade-up 8 px, 220 ms |
Reduced motion: card and stamp appear with a 200 ms fade.

### 7.2 Apply (frequent, light)

| Frame | Time | What happens |
|---|---|---|
| 1 | 0 ms | Tap "Apply". Press 0.97 |
| 2 | 100 ms | Button turns from Neel fill to `--success-soft` with a tick that draws itself (stroke 0 → 100%, 220 ms); label morphs "Apply" → "Applied" (shared "Appl") |
| 3 | 320 ms | Toast from bottom: "Sent to Ravi Traders. They usually reply in a day." Spring `snap`, auto-hides after 4 s, with Undo for 5 s |
No stamp here: applying happens many times a day.

### 7.3 Call (frequent, instant)

Tap "Call" → press 0.97 → phone app opens. No animation, no confirm screen. On return to Vyapar, a quiet row slides down from the top of the card (220 ms): "Did you talk to Ravi? Yes · Not yet". One tap.

### 7.4 Hired (rare, richest)

| Frame | Time | What happens |
|---|---|---|
| 1 | 0 ms | Employer taps "Hire" on an applicant. Confirm in the same sheet: "Hire Suresh for Electrician, Ameerpet?" button morphs "Hire" → "Confirm hire" |
| 2 | +0 ms | Applicant's photo circle grows to 96 px and moves to centre (shared element, spring `sheet`) |
| 3 | +300 ms | "HIRED" stamp presses over the lower right of the photo (spring `reward`, 9% overshoot). Android vibrate |
| 4 | +600 ms | Sign type line: "Suresh is hired" (wdth 118). Below: "We told Suresh. Call him to agree the start date." + "Call Suresh" |
| 5 | +900 ms | Other applicants: a quiet line, "Tell the 6 others this job is filled? Yes", never automatic |
The worker sees the same stamp on their side, on their application card, the next time they open Vyapar (not a push-time animation).

### 7.5 Credits added (rare, money)

| Frame | Time | What happens |
|---|---|---|
| 1 | 0 ms | Payment returns success |
| 2 | 0–600 ms | Balance number counts up from old to new (e.g. 2 → 12) in Money type, `--pay` colour. Fixed-width digits so nothing jumps. Each digit rolls vertically (odometer), 600 ms, `--ease-out` |
| 3 | 600 ms | Small "+10" chip pops beside it (spring `reward`), then fades after 1.6 s |
| 4 | 700 ms | Line: "10 credits = 10 posts. Edits are free." |

### 7.6 Empty states (calm)

- One line drawing on a ledger page: a few ruled lines (`--rule`), a short Sign-type title, one action.
- Example: "No jobs near Ameerpet yet" / "Widen to 10 km" (button) / "Or post what you need".
- Motion: the ruled lines draw in left to right, 40 ms apart, 300 ms each, once. Nothing loops.

### 7.7 Loading

- Skeleton cards with the real card shape (already shipped: shimmer in `polish-2026.css`). Keep it.
- Shimmer: 1.4 s linear sweep, paused when off screen. Reduced motion: static grey blocks.
- Never a full-screen spinner. Under 300 ms: show nothing (avoid a flash).

### 7.8 Pull to refresh (Discover)

| Pull | What you see |
|---|---|
| 0–40 px | A small shutter icon (3 lines) follows the finger 1:1 |
| 40–72 px | Lines spread apart (shutter opening) in step with the finger |
| Release past 72 px | Icon holds, lines slide like a rolling shutter (loop 900 ms linear) until data arrives |
| Done | "4 new near you" pill drops in under the header (spring `snap`), the list does not jump; tap the pill to scroll up |
Reduced motion: no line animation; text "Refreshing…" then the pill.

### 7.9 Page transitions

- Forward (opening a card): the card grows into the detail page (shared element via View Transitions), `default` spring feel, 280 ms. Card title stays in place visually as it becomes the page title.
- Back: reverse, 220 ms.
- Between hub sections: horizontal slide in the direction of the tapped item, 24 px plus fade, not full-screen slides ("fly, don't teleport").
- Already partly built (`vy-vt-*` in `globals.css`). Keep the timings; add the direction rule.

---

## 8. Other details people forget

| Area | Recommendation | Why |
|---|---|---|
| **Icons** | Keep Lucide-style line icons for UI (Vyapar is not Milavn; the emoji rule is for Milavn only). Stroke 1.75 px at 20 px, 2 px at 24 px, rounded caps. Trade tiles: use the existing original trade icons, filled shapes on tinted tiles | One stroke weight everywhere is what makes icons look designed |
| **Illustration** | Flat ink-line drawings on paper, one Neel accent, people from Indian working life (electrician, tailor, shop counter). No 3D blobs, no stock smiles | Fits the ledger story; cheap to make; light files |
| **Stamp mark** | A Vyapar stamp component (ring + Overline word) used for LIVE, HIRED, VERIFIED, PAID | One memorable symbol carries the brand across moments |
| **Haptics** | Android `vibrate(12)` on 3 moments; nothing else; respect a "vibration" setting off | iOS web has no reliable API |
| **Sound** | None now. Maybe later a single soft "stamp" sound, off by default | Shared phones, public places, Material and Awwwards guidance |
| **Texture** | No grain layer. The ruled ledger line is the only texture, and only on welcome, empty states and section headers | Trend evidence is weak; grain costs paint on budget Android |
| **Depth** | Cards: Krehel's layered hairline shadow instead of borders (values in section 2). Sheets: today's `--shadow-float`. No coloured shadows | Crisper on paper than a 1 px border; no glass |
| **Radius** | Keep today's scale (8/12/16/20/22/28). Apply the concentric rule: inner radius = outer − padding. Stamp and avatars round; buttons pill; cards 22 | A consistent radius language is premium; mismatched nested corners look cheap |
| **Press** | Every tappable card and button shrinks to 0.97–0.985 in 100 ms and springs back (`snap`) | The web's best stand-in for haptics |
| **Micro-copy** | Speak like a respected shopkeeper: short, warm, specific. "Ravi usually replies in a day." Not "Success!" No exclamation marks. Hindi आप, Telugu మీరు, Kannada ನೀವು, Marathi आपण | Owner rules on respectful Indic copy |
| **Numbers** | Indian grouping (₹1,25,000), tabular figures, Money role | Trust in money |
| **Density for older users** | 5–6 cards per phone screen, not 8. Main action 52 px tall, others 44 px. Text works at 200% system size | Google: bigger actions help 45+ users; density inverted U |
| **Dark mode** | Follow the phone. Same ledger story with blue-slate paper. Test stamp and Pay colours in dark | Already built; extend new tokens |

---

## 8b. Checked against the owner's design library

The KKAI design library (`KKAI/design-library/`) sets the owner's principles. Each concept in this report was checked against them.

### Design psychology

| Principle | How the direction complies |
|---|---|
| **Gestalt** (proximity, similarity, common region) | Pay amount sits next to the job title, not in a separate row. Every money figure looks the same (Money role, Pay colour), so similarity says "this is money". Cards are used only for real units (one job, one person). The ruled line groups a section with its header |
| **Visual hierarchy / selective attention** | One Neel fill per screen. Sign type only on rare moments, so it never competes with daily content |
| **Hick–Hyman** | The welcome ends on three goals, not a menu. "Hired" offers one next step (Call Suresh) and one optional question. No welcome carousel, no choices before value |
| **Recognition over recall** | Success screens show the real posted card, not a message. Label morphs ("Apply" → "Applied") keep the state visible where you tapped |
| **Jakob's law** | Standard sheets, back behaviour, pull to refresh, tap targets. The shutter and stamp are decoration of standard flows, never new gestures. Google's study: breaking patterns hurt |
| **Fitts** | Main action 52 px, others 44 px, bottom of the screen within thumb reach. The welcome can be skipped by tapping anywhere (largest possible target) |
| **Von Restorff** | The stamp is the one distinctive thing, used only for four states (LIVE, HIRED, VERIFIED, PAID). If it appeared on everything it would stop standing out |
| **Aesthetic-usability** | We expect the ledger look to make Vyapar feel easier, but we will test task success separately (find a job, apply, post) at 200% text and on a budget phone. Beauty is not proof |
| **Cognitive load** | Daily screens move less, not more. Motion explains a change (where a card went) and never asks to be watched |

### The 23 design rules (summary of fit)

- **Before designing (1–4):** user task first (rare moments are real tasks: posting, hiring); realistic content (Venkatesh, Kukatpally, ₹18,000); one goal per screen; foundations (type, colour, spacing) come before the stamp and shutter in the build list.
- **Visual (5–10):** one type family, six sizes; colour has roles (Neel = act, Pay = money, statuses with icon + word); one dominant idea per screen; decoration (ruled lines) stays behind content.
- **Interaction (11–17):** buttons look like buttons; every action gets feedback (press, morph, toast); Undo on Apply; hire never auto-tells others; complexity stays in sheets.
- **Robust (18–23):** designed for 360 px phones first; contrast checked by script; reduced-motion path for every storyboard; all states (empty, loading, error) covered; transform/opacity only, tested on a 4 GB Android.

### Behavioural design: ethical boundary

| Risk | What we do instead |
|---|---|
| Compulsive loops, variable rewards | No streaks, no random prizes, no confetti. The stamp rewards only the user's own finished goal (posted, hired, paid) |
| Fake urgency | "Closing soon" appears only when the poster set a real closing date. No countdowns, no "5 people are viewing" |
| Endless feed tricks | Discover lists end with a clear "That's all near Ameerpet" line and one action (widen the area). Pull to refresh shows "N new", it does not autoplay more |
| Hidden costs | Credits screen says "1 credit = 1 post. Edits are free." before payment, and the odometer shows the real balance |
| Hard exits | The welcome is skippable at once; nothing in the welcome asks for permission or payment |

### BONT typography advice

- **Few typefaces:** one family (Anek) for five languages. Complies.
- **Small scale, clear jumps:** six phone sizes (13.5 · 15 · 17 · 22 · 30 · 40). Width and weight give roles extra range without new sizes. Complies.
- **Titles of 1–5 words:** "Post is live", "Suresh is hired", "Namaste Venkatesh", "No jobs near Ameerpet yet". Longer explanations go in the body line under the title. Complies; translated titles may run longer, which the library notes is acceptable.

### How each welcome concept complies

| Concept | Psychology | Rules | Ethics | BONT |
|---|---|---|---|---|
| A. Shutter up | Familiar object (Jakob's law in the physical world); ends on 3 choices (Hick); skip anywhere (Fitts) | Runs during load, ≤ 1.2 s, reduced-motion fade (rules 21, 23) | First open only; no sign-up wall | Wordmark + 2-word greeting |
| B. The stamp | Teaches the one distinctive symbol (Von Restorff) before it is reused | Same limits as A | Celebrates arrival, not a reward loop | One word on the stamp |
| C. Five scripts | Shows each person their own script (recognition) | `font-stretch` only on one word, once (performance rule) | Lets people choose language; nothing is preset against them | One word at a time |

### Library motion foundation

This report builds on `01-foundations/motion/README.md` (purpose table, duration guide, easing rules, review checklist) and does not repeat it. Its "consumer marketplace" additions (the spring set and the delight budget) were added to that file as section 11. The candidate effects catalogue in `02-ui-patterns/interactions/README.md` (glass shatter, liquid glass, photo trail and others) was reviewed; none is adopted, because each is either decorative, costly on budget phones or against the no-glass rule. "Pond ripple" is closest to the stamp's ink bloom, but the stamp is tied to a meaning, so it stays.

---

## 9. What we will NOT do, and why

| Not doing | Why |
|---|---|
| Saffron, dark-first or "themed" looks | Owner rejected them (29 Sep 2026) |
| Glass, blur, gradients, glow, mesh backgrounds | Owner rule; glass fails contrast and costs GPU on budget Android |
| Inter, Poppins or a second display font | Generic; Anek already has the range, and one family keeps five scripts in one voice |
| Noto | Owner found it plain |
| Confetti, particles, mascots | Family's confetti suits a rare crypto backup; a job app's rare moments are serious (money, hiring). The stamp is our celebration |
| Bounce on daily actions | Feels toy-like; Apple and Material use non-bouncy springs for everyday motion |
| Narrow or negatively tracked Indian scripts | Hurts legibility; W3C conjunct rules |
| Splash screens with timers, onboarding carousels | Add waiting; Duolingo shows value first |
| Sound and iOS haptic hacks | Unreliable or unwelcome |
| Icon-only actions | Google's own study: removing labels hurt |
| Copying CRED, Airbnb or Revolut visuals | References for patterns, not templates (owner rule) |

**How this differs from KKAI Booking, on purpose:** Booking is a front-desk tool used 100 times a day ("no decorative animation", 150–250 ms, one light theme). Vyapar is a consumer marketplace where some moments happen once a month (first open, a hire, a post going live). The Delight-Impact Curve says those rare moments can carry more. So Vyapar keeps Booking's discipline for daily screens and adds a small set of rich, meaningful moments. Booking uses Outfit + Inter (Latin-first); Vyapar must speak five languages, so it uses one multi-script family.

---

## 10. Prioritised build list

| # | Item | Effort | Impact |
|---|---|---|---|
| 1 | Type roles: Sign, Money, Overline with Anek width axis (Latin), Indic overrides | S | High: the look changes everywhere |
| 2 | `--pay` and `--brand-deep` tokens; pay amounts and credits use them; contrast script updated | S | High |
| 3 | Motion tokens: `--ease-out` to `(0.23, 1, 0.32, 1)`, add `snap`/`sheet`/`reward` springs and CSS `linear()` versions | S | Medium |
| 4 | Stamp component (LIVE, HIRED, VERIFIED, PAID) with reduced-motion path | M | High: brand symbol |
| 5 | "Post is live" and "Hired" storyboards (7.1, 7.4) | M | High |
| 6 | Welcome Concept A, first open only, skippable, with reduced motion | M | High for first impression |
| 7 | Button label morphs (Apply → Applied, Post → Posting) and tick draw | S | Medium |
| 8 | Credits odometer (7.5) | S | Medium |
| 9 | Ledger empty states (7.6) and pull-to-refresh shutter (7.8) | M | Medium |
| 10 | Layered hairline card shadow, concentric radius audit, `text-wrap` balance/pretty | S | Medium |
| 11 | Concept C for unknown-language members | M | Low–medium |
| 12 | Test at 200% text and on a budget Android (4 GB) for every item above | S | Must |

Before building items 4–6 and 11, show the owner a short screen recording of each moment (owner rule: learn, show, then build).

---

## 11. Sources

**Typography**
- https://github.com/EkType/Anek
- https://ektype.in/anek-family.html
- https://ektype.in/anek-devanagari.html
- https://ektype.in/anek-telugu.html
- https://ektype.in/anek-kannada.html
- https://fonts.google.com/variablefonts?vfaxis=wdth
- https://nextjs.org/docs/app/api-reference/components/font
- https://github.com/vercel/next.js/issues/64960
- https://www.w3.org/TR/deva-gap
- https://www.w3.org/TR/ilreq
- https://www.w3.org/International/questions/qa-indic-graphemes
- https://jakub.kr/writing/details-that-make-interfaces-feel-better

**Colour**
- https://www.pantone.com/articles/press-releases/pantone-announces-color-of-the-year-2027-aqua-splash
- https://www.smithsonianmag.com/smart-news/pantone-2027-color-of-the-year-aqua-splash-a-blue-green-blast-from-the-past-180989969/
- https://uxplanet.org/thoughts-on-creds-ui-revamp-apr-2022-6d2b4dcfcfc6
- https://thehardcopy.co/phonepes-brand-identity-case-study/
- https://www.swiggy.com/corporate/wp-content/uploads/2026/07/swiggy-brandbook.pdf
- https://www.peoplematters.in/?p=45726
- https://www.newsbytesapp.com/news/business/zepto-overhauls-app-eliminates-deceptive-design/story
- https://design.google/library/expressive-material-design-google-research

**Motion**
- https://www.materialpalette.com/motion
- https://www.setproduct.com/blog/material-3-expressive-guide
- https://m3e.kyralabs.dev/foundations/motion/
- https://developer.apple.com/videos/play/wwdc2023/10158/
- https://github.com/nathangitter/fluid-interfaces
- https://benji.org/family-values
- https://github.com/emilkowalski/skills/blob/main/skills/emil-design-eng/SKILL.md
- https://rauno.me/craft/interaction-design
- https://motion.dev/docs/spring
- https://motion.dev/docs/react-accessibility
- https://web.dev/blog/same-document-view-transitions-are-now-baseline-newly-available
- https://web-platform-dx.github.io/web-features-explorer/features/linear-easing
- https://research.google/pubs/usability-hasnt-peaked-exploring-how-expressive-design-overcomes-the-usability-plateau/
- https://www.uxtigers.com/post/ux-roundup-20260831

**Owner's design library videos** (verified from descriptions and chapter lists; transcripts were not retrievable)
- https://www.youtube.com/watch?v=w7k7Z-6Cg44 (Buildercult, "Why Your Vibe-Coded App Looks Cheap")
- https://www.youtube.com/watch?v=_o6CdZh3FD4 (Proxima Forma, "16 Design Trends That Will Last Into 2027")
- https://www.youtube.com/watch?v=ysvJDTNVt2k (Web Design Lab, "8 Web Design Trends You CAN'T Ignore in 2027")
- https://www.youtube.com/watch?v=1NTKwpAVcHg (Self-Made Web Designer, "Give Me 7 Minutes")
- https://www.youtube.com/watch?v=MVOpq3WRnbo (Wyatt Feaster, psychology; content not verified, not used)
- https://www.youtube.com/watch?v=b-wLtVJHOYA (BONT, typography; via the library)

**Welcome and onboarding**
- https://www.aicssanimations.com/guides/onboarding-animation-examples
- https://rive.app/blog/duolingo-s-ai-powered-video-call-brings-lily-to-life
- https://60fps.design/shots/revolut-welcome-3d-phone-animation
- https://60fps.design/shots/revolut-welcome-3d-company-coins-flip-animation
- https://60fps.design/apps/family
- https://news.airbnb.com/airbnb-2025-summer-release
- https://medium.com/@waldobear002/airbnbs-new-lava-icon-format-a-technical-deep-dive-b2604626c7e0
- https://developer.android.com/develop/ui/views/launch/splash-screen
- https://www.uxpin.com/studio/blog/splash-screen/

**Other details**
- https://dev.to/wingo-ui/web-vibration-api-haptic-feedback-on-android-and-iphone-32bk
- https://x.com/firt/status/2028807962295230776
- https://m2.material.io/design/sound/applying-sound-to-ui.html
- https://www.awwwards.com/being-smart-with-sound.html
- https://www.creativebloq.com/design/graphic-design/texture-warmth-and-tactile-rebellion-the-big-graphic-design-trends-for-2026
- https://www.screamingfrog.co.uk/blog/design-trends-shaping-2026/
- https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9376262/
- https://arxiv.org/html/2504.12690v1
- https://www.mindinventory.com/blog/mobile-app-ui-ux-design-trends/ (trend list, weak)

**Method note:** contrast ratios and spring settle times in this report were computed with a small script (WCAG 2 relative-luminance formula; damped spring simulated at 600 steps per second, settle = within 0.1% of target).
