# Vyapar revenue plan

**Status, 9 December 2026:** post credits are decided and built (FR78). Everything else under "Proposed model" that is not in "What exists today" is still a proposal.

## What promotion was for

From the pricing source, `docs/PreStartResearch/vyapar/ForKhatri_Vyapar_Final_Pricing_and_Revenue_Model_v1.docx`, and BR10, approved by the owner on 12 September 2026:

> "Keep opportunity discovery free for the community; monetize additional economic value created around the opportunity network."

Promotion lets a business or poster pay to reach **more of the right people**. It is always labelled Sponsored. It cannot buy a better organic position, verification or reputation, or reach people the post does not fit. The document says "Boosting is paid relevant distribution, not pay-to-win ranking."

## What exists today

| Product | Price in the catalogue | Who pays |
|---|---|---|
| Boost: 3, 7 or 14 days | ₹149, ₹299, ₹499 | Anyone promoting a post or verified profile |
| Business Workspace | ₹799 a month, ₹7,990 a year | Businesses. Includes the higher direct-call limit (FR75) 10 post credits a month (FR78) and one 3-day boost a month (FR79) |
| Campaign | ₹1,990, ₹3,490 | Businesses and organisations |
| Post credits: 1, 5 or 10 | ₹99, ₹449, ₹799 | Anyone who has used their free posts |

Tax is extra. Payments run in a test sandbox, so **no money can be collected until a payment gateway account is live** (BACKLOG B1).

## The new ideas

| Idea | Recommendation | Why |
|---|---|---|
| Hire subscription | **Yes, main income** | Recurring, and paid by those who earn from hiring. WorkIndia does this: its [pricing page](https://www.workindia.in/pricing/) lists ₹2,350 for 30 days, including 100 candidates unlocked from its database |
| One credit per post, edits free | **Yes, for businesses after a free allowance** | The approved plan keeps ordinary posting free because an empty app earns nothing. A household needing a plumber should never need a credit |
| Workers pay for more alerts and easier searching | **Convenience only, later** | Extra saved searches or summaries are fine. Delaying or hiding job alerts from people who do not pay is not: the approved plan says members do not pay to find work |
| Workers pay to be found by customers | **Yes, as a labelled Sponsored profile** | This is the boost that already exists |
| Workers pay for priority after quoting | **No hidden priority** | The customer would see the payer first, not the best fit. This is the pay-to-win the approved plan prohibits |

## Proposed model

1. **Free:** searching, applying, quoting, job alerts, 5 direct calls a day, and 2 posts a month for everyone.
2. **Post credits:** 1 credit = 1 post. Edits are free. When they run out, recharge or wait for next month's. Details in FR78.
3. **Hire plan (businesses):** monthly credits, 50 direct calls a day, team access and reports.
4. **Boost (posts and worker profiles):** labelled Sponsored, shown only to people it fits.
5. **Campaigns:** for organisations.

Prices and the numbers above are starting points to test, not findings.

## Keeping promotion income coming

- **Sell it when it helps.** Offer a boost when a post has had few replies after two days, not on every screen. Built (FR79).
- **Show the result.** Views, calls and requests from the boost beside the ordinary ones. People buy again when they can see it worked.
- **Cap the number of Sponsored places.** One per Discover view and two per search today. More would make the list feel bought.
- **Do not sell what cannot be delivered.** If too few people match, say so before payment.
- **Include one boost a month in the hire plan,** so subscribers learn its value.
- **Watch:** repeat purchase rate, cost per reply, reports about ads, and free members' return rate. If the last falls, reduce ads.

## Decided by the owner, 9 December 2026

1. One credit per post. When credits run out, recharge or wait for the next month. This changes the approved plan (BR11).
2. Two free posts a month for everyone.
3. Starting prices before GST: 1 post ₹99, 5 posts ₹449, 10 posts ₹799. The ₹799 plan includes 10 posts a month.

## Still to decide

1. Charging workers: a lawyer should check any fee on workers before launch (BACKLOG D1 covers fees on earnings).

## Build order

Built: post credits (FR78), the "few replies" offer and one boost a month in the plan (FR79). Left: the Razorpay account and keys. See RUNBOOK.md, "Turn on real payments".
