# Vyapar backlog

Last updated: 29 Sep 2026.

This file lists what is still open after the Upwork + WorkIndia competitive build of 28–29 Sep 2026. Everything else from that build is done and checked. Each item says why it is open and what would unblock it. The "Next builds" section is the recommended order from `VISION-2040.md`.

## Blocked outside the team

| # | Item | What's built on our side | What unblocks it |
|---|---|---|---|
| B1 | **Real payment payouts and money held until approval** | Contracts, milestones and funding through the dev sandbox. A ledger records held, released and refunded amounts. 14-day auto-release. The worker fee stays at 0. | Razorpay merchant account (BLOCKER-01). Then add a payout adapter behind the "released" ledger entry. |
| B2 | **AI with Claude** (drafting, reading photos, shortlist wording, proposal help) | Everything runs on the built-in rules today. The Claude code path is built and tested offline. Photo reading returns "not available" without it. | Set `ANTHROPIC_API_KEY` and `AI_PROVIDER=anthropic` in `vyapar-service/.env`, then re-run `scripts/check_ai.py` and try one real photo. |
| B3 | **Better Hindi/Telugu voice** | Voice input uses the browser's speech recognition in en-IN, hi-IN and te-IN, and every field is confirmed before it is saved. Published accuracy is weak for Telugu. | A Bhashini API key (free government service; apply now). |
| B4 | **Masked phone numbers** for calls before acceptance | Calling hours, daily cap, matching-only callers, "WhatsApp only" as the default, and honest disclosure text. | An Exotel- or Knowlarity-type virtual number vendor (logged in `09a-external-dependencies.md`). |
| B5 | **Push, SMS and WhatsApp notifications** | The in-app inbox, and outbound webhooks for host platforms. | The host platform's delivery channels, and a VAPID/SMS/WhatsApp Business setup. |
| B6 | **Real credential checks for professionals** | Trust pack (30 Sep): members claim ICAI, NMC/state medical council, NCAHP, State Bar Council, CoA or DigiLocker entries; the badge reads "Pending check" until an operator checks the register in the existing verification queue, then "Registered with {council} · Checked on {date}", re-checked yearly. `CredentialRegistry` adapter with a dev stub that never claims a check. | A register lookup per council, or DigiLocker requester access through API Setu (logged in `09a-external-dependencies.md`). Then set `CREDENTIAL_REGISTRY`. |
| B7 | **Cross-border client payments, advances on approved work, ONDC business matching** | Not started (from the Vision). | A licensed cross-border payment partner, a lending partner through MOD07, and ONDC network registration. |

## Needs a decision or review

| # | Item | Notes |
|---|---|---|
| D1 | Legal review before Vyapar ever takes a fee from workers | A fee on workers' earnings may make Vyapar an "aggregator" under the Code on Social Security (1–2% welfare levy). `CONTRACT_PLATFORM_FEE_BPS` stays at 0 until a lawyer checks it. |
| D2 | Wording of two privacy messages | `privacy:delete.blocked` and `privacy:delete.done` were written during the build. They need checking against the real deletion rules. |
| D4 | Purge leftover critique test rows | The Pass-5 critique closed or withdrew its test data through the product, but a direct database purge was not permitted. Closed posts, withdrawn requests, their notifications and some privacy acceptances remain in the dev DB. The old test posts "CHAT CHEF" and "Chat Bandar Cheft" are also still live. The purge needs owner approval. |
| D5 | Translate link on notes | `TranslateLink` is built and stays hidden until `NEXT_PUBLIC_TRANSLATE_URL_TEMPLATE` is set (placeholder in `.env.example`). Choose a translation service, for example Bhashini. |
| D3 | Where "Startup operations" sits in the skills list | It sits under Software & IT. Moving it also changes the onboarding skill suggestions. |

## Next builds (recommended order, from `VISION-2040.md`)

1. **Trust pack.** Backend and API done 30 Sep 2026 (`references/imp-trust-pack.md`); the web screens are next.
   - Done: the scam shield on every text a poster writes; pay on every post; a "paid on time" count confirmed by the person paid; every applicant gets a final status and a polite closure; a human appeal for every restriction.
   - Done: profession-aware profiles (advocates and architects get no promotion, no reviews and no ranking boost) and council badges (manual check; the register lookups are B6).
   - Open: a lawyer's one-time review of the advocate and architect templates (VISION item 5 names it as a precondition). `profession_rules.rules_checked_on` records the date.
2. **Voice first with Bhashini** (needs B3), plus voice answers to a poster's questions.
3. **A personal work agent** for workers, professionals and posters: plain-language standing instructions, with limits, a log and undo (needs B2).

## Housekeeping

- Repo-wide `npm run lint` still reports older `set-state-in-effect` errors in files outside this build. Every file touched in this build lints clean.
- The development data has about 20 active posts. Under the stricter Discover rules (each post in one row only, rows of fewer than 3 hidden), some people's home looks sparse until more real posts arrive. The sparse-home state is designed for this.
- Check scripts to re-run after any backend change (all on a private port):
  - `check_structured_hiring.py`
  - `check_backend_b.py`
  - `check_ai.py`
  - `check_contracts.py`
  - `check_admin_console.py`
  - `check_profile.py`
  - `check_trust_pack.py`
  - web `scripts/check-i18n-keys.py`
  - web `scripts/check-contrast.mjs`

## Added 9 Dec 2026

| # | Item | Notes |
|---|---|---|
| R1 | Revenue decisions | Post credits are decided and built (FR78). Credit prices are agreed. Paid worker benefits are still open in `REVENUE-PLAN.md`. |
| R2 | Workers must opt in to direct calls | The list is empty until workers turn on "Let people nearby call me directly" (FR74). Ask for it at sign-up for urgent trades. |
| R3 | Native check | The new Hindi, Telugu, Marathi and Kannada wording (contact.direct, explore.scope) needs a native reader. |
| R4 | Education filter | WorkIndia filters jobs by education. Vyapar posts do not store it, so a filter would need a new field on posts. |

## Supply (added 2026-12-09, from FUNCTION-CHALLENGES V-3)
- **S1. First supply for the empty screens.** Fewer than ten live posts and few opted-in workers make "For you" and "Need someone now" look empty. This is a people task, not a code task: ask each Samaj chapter to bring its first 30 to 50 businesses and workers (with "Let people call me" switched on for those who agree), and to post the first week of real needs. Measure: a live post for each of the ten commonest trades within 5 km in the launch city.

## Clear and alive (24 Dec 2026)

Done: Activity opens with "Needs you" and the tab carries the count; every screen belongs to one tab; Post is one tap; posts and business pages have a trade-coloured top with the action above the small print; suggested posts and profiles are icon rows that say why; settings say "Not saved yet" and "Saved", and ask before unsaved changes are lost; a form's main button is never grey, tapping it says what is missing (`GoButton.tsx`); amounts (more than 0, up to 10 crore), dates that have passed, experience (0 to 60 years) and service distance (1 to 500 km) are checked on the server as well.

- **Translations.** New texts are English only, as the owner decided: other languages show English for them until every app is finished. `check-i18n` lists the missing keys.
- An enquiry thread and a promotion page still move a little while loading (contact and payment blocks arrive last).
- Admin forms still use the grey button with a reason (`DisabledReason.tsx`).
- Not tried on a real phone or in Safari.

## The start film and the 3D pictures (24 Dec 2026)

The owner asked for more than colour layers, and for a start screen with "a person walking on street of shops to find job". A first version drawn as flat cartoons was rejected ("output is so cheap"). Vyapar now has a five-second 3D film and matching 3D pictures, all from one scene kit (`docs/start-film`).

- The film (`WelcomeFilm.tsx`, `lib/welcome.ts`, `public/start`) plays once per device when Vyapar opens, on the home and first-run screens only; a tap or a key skips it. `?intro=1` plays it again. Reduced motion, data saver, 2G and a slow start get a still picture. Automated browsers skip it unless they use `?intro=1`.
- The street over the greeting (`Street.tsx`) follows the hour in India: morning, day, evening, night. The dark theme always has the night.
- Every kind of work has its own object (`Scene.tsx`, `public/art`). A new skill or category needs a line in `Scene.tsx`; without one it uses its category's object.
- Signs and sample businesses have generic names only ("Home bakery", not an invented brand): seeds, `seed_marketplace.py` and migration 037. A database that already holds the samples needs 037 run once.
- Objects land once when they appear and lift a little under a mouse. Nothing loops for ever.

## Calmer Home, small 3D icons, real photos (24 Dec 2026)

Asked whether Vyapar looks world class, the honest answer was "mostly, not yet". Four of the gaps are closed here.

- Home on a phone is greeting, search, trades, first job. Posts | Businesses is only in the bar at the bottom, and the filter row opens from the button beside the search (it stays open while a filter or "All posts" is in use). "See all posts" ends the page. Wide screens are unchanged.
- Every trade tile shows a small 3D object (`TradeArt`, `public/art/i-*.webp`, `art` in `trades.tsx`) in place of a line icon. Line icons stay below 40 px and in menus.
- Trades that fill a list have two to four pictures (`MORE` in `Scene.tsx`). A title that names one gets it ("leaking kitchen sink"), neighbours in a list never match when the trade has a second picture, and a post keeps its picture on its own page.
- A member can add, change or remove their own photo on "You" (`PhotoPicker.tsx`, `app/services/photos.py`, migration 038). It leads their card, their profile and the "about the poster" box. It is cropped and shrunk on the phone, which also drops where it was taken, and is kept in the database because the hosted site has no lasting disk. Seeded stock pictures are never shown as a member's photo. Advocates get none: their council's list of allowed details has no photo.
- **Account photo (built 25 Dec 2026).** A photo added in Vyapar belongs to Vyapar. Before saving, a box that starts ticked asks to use it on the ForKhatri account too; an account that has a photo offers it here with one tap; each side is removed on its own. Needs platform migration `010-member-photo.sql`, and the member's real ForKhatri session (the hosted demo signs in with sample people, so the box is hidden there). A lawyer should confirm that a pre-ticked box is good enough consent.
- Fixed on the way: a delete with an empty reply was reported as "Action failed", and two people loading the feed at the same moment could deadlock on the badge refresh (`app/reputation.py`).

## Compared with Upwork and WorkIndia (25 Dec 2026)

Done: on wide screens the search stands on the street's edge and the doubled tabs are gone, so the first jobs are on the first screen; on a phone a job's pay, Apply and who posted it (verified, how fast they reply, how many have responded) fit one screen, and Apply stays in reach while reading; "Why this / More like this / Not interested" moved below the job.

Open: neither app could be opened side by side here, so the comparison rests on published pages and reviews. A timed test with five real people (find a job, apply, post a job) is the proof still missing.

## Reviews after the work ends (25 Dec 2026)

Built (migration 039, `scripts/check_reviews.py`): the review is asked for on the finished contract or conversation; the words to pick from follow which side the person was on; both stay hidden until both are written or 30 days pass, and the person is told when the other has written; one reminder in the last week; one public answer; work won through a job post now shows on the worker's profile; people who hire have their own tab, and a job shows "9 of 10 people who worked for them recommend them" from three reviews up.

Left out on purpose: stars and a single score (DEC-001), private feedback to the platform, paying or nudging for good reviews.

Open: other languages for the new texts; whether 30 days is too long (Upwork and Airbnb use 14) once real answers can be counted.
