# Confusing functions, module by module

Started 2026-12-09. Source: the October 2026 critique (`docs/Critique/`), the backlogs, and what was found while building Vyapar and making the leaders video. Items marked **(Oct)** come from the October critique and have **not** been re-checked in the running apps since the November work.

## How we work through this list

1. Claude picks the next open item and checks it in the running app first.
2. Claude asks the owner questions with options. The owner selects and adds their own thoughts.
3. The decision is written into this file (the "Owner decision" line).
4. Claude builds it, checks it on screen, and updates the module's functional requirements (`02-functional-requirements.md`) and technical requirements (`07-tech-reqs.md`). Business requirements change only if the decision changes the product's purpose.
5. The item is marked **Done**, with the FR and TR numbers.

Statuses: **Open**, **Asked** (waiting for the owner), **Decided**, **Building**, **Done**, **Parked**.

---

## All of ForKhatri

| # | Challenge | Status | Owner decision |
|---|---|---|---|
| P-1 | Feels like five apps: separate looks, bells and words for the same thing (Oct) | **Open, my recommendation** | Unread count per module on the hub bell and tiles, shared words from the glossary, one bell position; to build after the string rename |
| P-2 | Phone-only members cannot reset a password and sign-in texts are not connected (Oct) | **Backend done** (2026-12-09) | Set, change or reset by code or current password; see `docs/ParentApp/PASSWORD-SET-RESET.md`. Profile-menu screen and real SMS still to do |
| P-3 | "Verified" means a different check in each module, so badges promise more than the check (Oct) | **Defined** (2026-12-09) | Four levels, never a bare "Verified"; see `docs/ParentApp/VERIFIED-GLOSSARY.md`. String rename in the modules not done yet |

## Mangalya

| # | Challenge | Status | Owner decision |
|---|---|---|---|
| M-1 | Nobody can see who may do what (candidate, parent, sibling, relative, broker). Parents send and accept requests; siblings and relatives can only suggest | **Done** (2026-12-09) | Explain on each person in the circle and at the moment of a blocked action. A sibling or relative who **makes** the profile can send from the start; one who joins **asks**, and the candidate, a parent or guardian (or the maker while the candidate has not taken over) answers. No admin queue. Answering incoming requests stays with the candidate and parents, except a maker-run profile with no parent in the circle. Docs: FR138-FR140, TR106-TR108 |
| M-2 | Plan prices: "From ₹590 a month" is really ₹7,079 paid up front (Oct) | **Done, no change** (2026-12-09) | Owner: the revenue model is okay, move on. Plans, prices and Assisted stay as they are; Gold keeps "who viewed you" and "who shortlisted you". The shop-partner and ForKhatri-coupon direction is a later idea (wedding arrangements, BR25) |
| M-3 | "Strong match" gives no hint of what was filtered out | **Done** (2026-12-09) | Owner: do not overload; parents should know the proper points; bride and groom also see the personal information kept open for them (profile photos and prompts, already so); keep "Strong match / Good match". Built: one line on Discover ("N profiles are hidden by your must-haves. Change") and a "Differs on" line on How you fit each other. Docs: FR141-FR142, TR109 |
| M-4 | Horoscope result shown beside "Strong match", which can contradict the family's own tradition (Oct) | **Done** (2026-12-09) | Owner: horoscope only in its own tab (the header chip removed); filters stay optional and off by default. Owner added: kundli matching of any two people must be easy to find, with one date-and-time field and names. Built: menu item "Kundli matching" after Discover, name fields, one date-time field, names in the result. Docs: FR143-FR144, TR110 |
| M-5 | Screenshot guard blanks the page for honest users and cannot stop a second phone (Oct) | **Done** (2026-12-09) | Owner: add a faint viewer watermark; keep the guard. (The guard already covers only on Print Screen or a hidden tab, not on a plain window blur, so the October worry was partly out of date.) Built: the viewer's own name and date, faint, over every screen. A native app for real blocking is not planned yet. Docs: FR146, TR112 |
| M-6 | "Photos confirmed as their own" claims more than the browser check proves (Oct) | **Done** (2026-12-09) | Owner: say what was done. Badge now "Live photo check passed" plus "a live camera check, not an identity document check". A human check is the planned replacement. Docs: FR147, TR113 |

## Vyapar

| # | Challenge | Status | Owner decision |
|---|---|---|---|
| V-1 | Too many paid options at once (2 free posts, credits, the ₹799 plan, boosts, the plan's free boost) | **Done** (2026-12-09) | Owner: one page "My posts, plan and promotions"; the Publish screen says only the total. Built: the page (posts, plan, free promotion, running promotions, buy), one hub card instead of two. Docs: Vyapar FR80, TR105 |
| V-2 | Job seekers and service sellers share one list; a cook looking for work shows under "Ask for a price" (Oct) | **Done** (2026-12-09) | Owner chose "right button, same list". People who show "Looking for work" get that tag and "Invite to apply"; sellers keep "Ask for a price". Docs: Vyapar FR81, TR106 |
| V-3 | Empty screens: about 6 live posts, so "For you" is often empty; the urgent-call list is empty until workers opt in | **Done, no code** (2026-12-09) | Claude's recommendation (owner: "you recommend"): the empty states already point to a next step, so the fix is supply, tracked as Vyapar BACKLOG S1 (each chapter brings its first 30-50 businesses and workers). Docs: Vyapar FR section "V-3" |
| V-4 | The post form still offers "event", which belongs to Milavn (confirmed in the current code) | **Done** (2026-12-09) | Word removed in five languages; no link out. Docs: Vyapar FR82, TR107 |
| V-5 | Alerts say "New match" for jobs that do not fit the person's skills (Oct) | **Done** (2026-12-09) | A strong match needs a really shared skill. Docs: Vyapar FR83, TR108; check_match_alert_skill.py |
| V-6 | A live post can be edited into a different job, reusing one credit for a new job | **Done** (2026-12-09) | A published post keeps its kind of work: skills may change but one must stay. Docs: Vyapar FR84, TR109; check_post_credits.py |

## Counsel

| # | Challenge | Status | Owner decision |
|---|---|---|---|
| C-1 | Counsel and Vyapar overlap: a CA can list free on Vyapar, so why pay on Counsel? The difference is not explained | **Done** (2026-12-09) | Claude's recommendation: a line on every profile ("private, paid, one-to-one time; price before you book"). Docs: Counsel FR-137 |
| C-2 | "Verified professional" can be worn by someone with an unrelated certificate (Oct) | **Done** (2026-12-09) | Badge renamed "Identity and credential checked" with a plain explanation. Docs: Counsel FR-138 |
| C-3 | Legal, tax and health notices appear only at the payment step (Oct) | **Done** (2026-12-09) | Notice shown on the profile before About, and carried on cards. Docs: Counsel FR-139, TR-20/21 |
| C-4 | Lawyer profiles show stars, prices and named reviews, which a 2024 court ruling suggests is not allowed for lawyers (Oct; not re-checked) | **Done, cautious** (2026-12-09) | Legal-advice consultants show no stars, no reviews, no rating badges (reversible after a lawyer's opinion). **Legal call: please have a lawyer confirm** before ratings are ever switched back on, and whether prices may stay. Docs: Counsel FR-140 |
| C-5 | Video only: some members cannot join behind strict networks, and many elders prefer a phone call (Oct) | **Done, no code** (2026-12-09) | The room already has voice. The missing piece is a TURN relay (Counsel BACKLOG B4). |
| C-6 | Counsel is near-black, although the owner rejected dark looks for Vyapar (Oct) | **Done, no change** (2026-12-09) | Counsel opens light cream; dark only when the device asks. |

## Milavn

| # | Challenge | Status | Owner decision |
|---|---|---|---|
| ML-1 | The app does not say what it is mainly for: Samaj calendar, or networking in your city | **Done** (2026-12-09) | Welcome and tagline now say "Meet our people, near you ... grow your network". Docs: Milavn FR167 |
| ML-2 | Tapping "Interested" may let a person message everyone attending (Oct) | **Done** (2026-12-09) | Messaging needs a shared circle or a confirmed spot; "Interested" no longer opens it. Migration 058. Docs: Milavn FR168, TR42 |
| ML-3 | Women-only groups rely on people declaring they are women (Oct) | **Done** (2026-12-09) | The organiser also approves each joiner (forced, and existing groups updated). Migration 059. Docs: Milavn FR169, TR43 |
| ML-4 | The event creation form is very long on a phone (Oct) | **Done, no change** (2026-12-09) | Already four questions plus "More options". Docs: Milavn FR170 |
| ML-5 | Test groups such as "QA Adyar satsang" may be visible to real members (Oct) | **Done** (2026-12-09) | Five groups named "QA ..." (made 2026-10-06) are in the development database. Deleting them was blocked as destructive; one line does it: `delete from milavn_circle.circle where name ilike 'QA %'` (the members and posts inside go with them). Say "delete them" and I will. Docs: Milavn FR171 | Owner said to use my recommendation: the five QA groups were deleted by exact name.

---

## Suggested order

1. M-1 and M-2 (Mangalya: who does what, honest prices)
2. V-1, V-4, V-5, V-6 (Vyapar)
3. C-1, C-3 (Counsel)
4. ML-1, ML-2 (Milavn)
5. The rest, then P-1 to P-3

## Decision log

**2026-12-09, M-1 (Mangalya, who can do what)**
- Owner chose: explain on each member of the circle (one line each) and at the moment of a blocked action (a hint that says what to do instead).
- Owner said: an elder sibling may be looking after a brother or sister when the parents are not there, and then needs to send requests. Do not block it.
- Claude's proposal (awaiting the owner's confirmation): keep "suggest" as the starting role for siblings and relatives, and add a way to give one person "can send requests for [name]". Every request they send is shown as "Sent by [name], [relation], for [candidate]" and the candidate and parents can see it and withdraw it. See the follow-up question below for who may give that right and whether it includes answering requests.
- Owner's answers to the follow-up: (1) parents may be absent, so the case needs thought; (2) a sibling's approval can go straight to the bride or groom, otherwise to admin; (3) a sibling who **creates** the profile should automatically have direct access.
- What the code does today: the check "is this person a parent or guardian" is written in four places (`connection/interface.py` send-on-behalf, `routes/connection.py` who may decide, `routes/profile.py`, `agents/interface.py`). Siblings and relatives are refused sending (`OnBehalfRoleNotAllowed`) and may only suggest.
- Claude's plan for confirmation: see the next entry once confirmed.

**2026-12-09, M-1 built and checked**
- Final design as agreed: see the table row above. The owner's questions "what if the parents are not there" and "approvals could go to admin" were answered this way: the profile always has a maker, so the maker (or the candidate) approves; an admin queue would show staff who is related to whom and would rarely be needed.
- Built: migration 069 (applied to the development database), `home_circle` rules and three endpoints, notifications in five languages, the circle screen (a line on each person, an approval card, "Ask to send requests", "Let them send requests", "Stop them sending") and the hint on a profile when someone cannot send.
- Checked: `python -m scripts.check_acting_for` 33 of 33; the circle screen looked at on a phone as Ananya with her brother's ask pending; type check and lint clean. Not clicked through on screen: the profile-page hint, and the sibling's own side ("Ask to send requests").
- Still needed: a native speaker should check the Telugu, Hindi, Marathi and Kannada wording (the new lines and the four notifications).

**2026-12-09, M-2 (plans and prices), first answers**
- The owner first read "Gold" as selling gold; clarified: it is Mangalya's paid membership plan (Free, Gold, Assisted on the Plans page).
- Owner on Gold's benefits: "with Gold they should get all advantage". So Gold **keeps** both "who shortlisted you" and "who viewed you". This conflicts with the guardrail of no visitor lists (critique H4); the guardrail note should be updated to say Gold members may see who viewed and who shortlisted them. Decision recorded, not yet built (nothing to change in code).
- Owner on the direction of Mangalya's money: Mangalya should not be about selling prices. It helps families with **near, trusted shops that applied and were approved by an admin** (the wedding arrangements partners, BR25), and, as a future idea, families who join through ForKhatri get **discounts from ForKhatri coupons**. To be turned into a decision after the owner sees the Plans page (screens sent) and answers: how prices are shown, and what Assisted is.

**2026-12-09, M-2 closed.** Owner: "Revenue model is okay, we will move further." No code change. If the "paid once" wording is wanted later, it is a one-line text change on the Home card (locales/*/home.json, key `from`).

**2026-12-09, M-3 built and checked.** The fit panel already marked each wish Yes, Close, Different or Not shared (so the critique was partly out of date); what was missing was a way to see the differences at a glance and the number of profiles left out. Both added, kept to one line each. Owner's "decide which is best" was applied: a count on Discover, never names. Not changed: the label words. Still needed: native check of the Telugu, Hindi, Marathi and Kannada lines.

**2026-12-09, M-4 built and checked.** Header chip removed; Manglik and horoscope filters unchanged. New from the owner: the standalone Kundli matching tool existed (`/horoscope/check`) but was reachable only from a Home card, so it is now in the main menu, with one date-and-time field and a name for each person; checked end to end on a phone screen (Ravi Kumar & Ananya Reddy: 5 of 10 poruthams, 11 of 36 gunas). Still needed: native check of the new Telugu, Hindi, Marathi and Kannada labels.

**2026-12-09, M-4 extra (owner): coordinates.** "If people keep longitude and latitude we should get the location." Built for Kundli matching (FR145, TR111): one latitude-and-longitude box, the screen says where it is, the match uses the coordinates. To confirm with the owner: the same box on a profile's horoscope birth-place field.

**2026-12-09, M-5 built and checked.** Faint viewer watermark on every screen; guard unchanged. Checked on a phone screen. Not done: a native app (the only real way to block screenshots).

**2026-12-09, M-6 done. All six Mangalya items (M-1 to M-6) are closed.** Remaining lists: Vyapar (V-1 to V-6), Counsel (C-1 to C-6), Milavn (ML-1 to ML-5), whole app (P-1 to P-3).

**2026-12-09, V-1 built and checked.** Server answer extended and checked (check_post_credits.py, all pass); page and hub card looked at on a phone screen (the plan section appears only for a member who holds a plan, and no dev member does, so it is covered by the script, not by a screenshot). Still needed: native check of the new Telugu, Hindi, Marathi and Kannada lines.

**2026-12-09, V-2 built and checked** on a phone screen (Arjun Tandon, who shows "Looking for work"). From here on Claude picks the recommended option (owner's instruction) and records it.

**2026-12-09, V-3 to V-6 done. All six Vyapar items (V-1 to V-6) are closed.** Notes: (1) my earlier runs of `check_backend_b.py` used up the free posts of four development members (test posts deleted, usage left); I removed those eight rows and made the script start its server with post credits off so it cannot do that again. (2) `check_backend_b.py` still shows 2 failures that are the same with and without these changes: "saved search: no alert once the daily cap is used" and "themed rows" (the second is the thin-supply issue, V-3). (3) Native check of the new Telugu, Hindi, Marathi and Kannada lines is still needed. Remaining: Counsel C-1 to C-6, Milavn ML-1 to ML-5, whole app P-1 to P-3.

**2026-12-09, C-1 to C-6 done (Counsel). One call for the owner (legal):** ratings and reviews are hidden for legal advice only; please have a lawyer confirm that, and say whether prices may stay on lawyers' profiles. Checked through the API (6 providers) and on a phone screen (Arjun Nair, advocate). Remaining: Milavn ML-1 to ML-5, whole app P-1 to P-3.

**2026-12-09, ML-1 to ML-4 done; ML-5 needs your word.** Checks: `scripts/check_message_rule.py` 4 of 4 pass; Milavn service tests 59 of 60 (the one failure is unrelated, noted in TR43). Remaining: whole app P-1 to P-3.


**2026-12-09, whole-app items:** P-2 backend built and tested (set/reset by code), P-3 glossary written, P-1 left as a recommendation; ML-5 closed. Nothing is committed.

**2026-12-09, revenue models.** Owner took my recommendations on every module (see `docs/REVENUE-MODEL.md`). Built: Counsel fee 10% consultant-paid (migration 012, `/provide/fee`, strings read the percent), Mangalya home plan card shows the real upfront price. Written down, not built: ownership (Section 8 company, pending lawyer and CA), Vyapar business plan, partner and lender referral fees, Welfare Trust wording.

**2026-12-09, blockers parked.** Ownership, gateway account, GST, refund rules and the lawyer check are now the backlog list at the end of `docs/REVENUE-MODEL.md`.

**2026-12-09, decision agreed:** billing, invoicing, refunds and accounting are external; ForKhatri keeps order status and the vendor reference only (`docs/REVENUE-MODEL.md`).
