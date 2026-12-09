# ForKhatri revenue model (owner took the recommendations, 2026-12-09)

Principles: the core is free for members; no ads; members never pay a hidden amount; ForKhatri never holds members' money; no figure is promised that has not been checked by a chartered accountant (CA) and a lawyer.

| Module | Revenue | Status |
|---|---|---|
| Mangalya | Plans: Gold (3, 6, 12 months), Assisted (6, 12), Agent, Agent Connect; prices are data an admin can change. Home and plans pages show the real upfront price with GST, monthly figure as small print. Later: approved wedding-service partners pay a listing or referral fee; members get ForKhatri coupons, never higher prices. | Plans built; home price display fixed 2026-12-09 (FR148). Refund rules still need the owner. Partner fees later. |
| Vyapar | Post credits (1 credit = 1 post, 2 free a month, then packs) and promotions, built. Next: a business plan (monthly credits plus one boost) for shops and employers. Job seekers and workers always free. | Credits and boosts built; business plan not built. |
| Counsel | Consultant pays a 10% platform fee (setting); the member pays only the listed price. | Built 2026-12-09 (FR-141, FR-142, TR-23, TR-24). |
| Milavn | Free to members. Revenue only from clearly marked sponsors of Samaj events. Paid tickets wait for a licensed payment route. | Nothing built (by design). |
| MOD06 Payment Services | Partner and merchant commissions and coupons only. Never holds members' money (would need an RBI licence). | Not built. |
| MOD07 Loans and Finance | Referral fees from RBI-regulated lenders only. No fee from members, no Samaj-guaranteed loans, no repayments through ForKhatri. | Not built. |
| AI | Basic help free; smarter help comes with Gold, Assisted and the Vyapar business plan. | Attaches as each plan is built. |
| Welfare Trust | Promise: "a share of net surplus, published every year", not "all earnings". | Wording decided; lives in MOD07. |

## Decisions
1. Ownership: a Samaj-owned Section 8 (non-profit) company, surplus applied to welfare. **Needs the owner, a lawyer and a CA to confirm**; it decides tax and what can be promised.
2. Counsel fee 2% to 10%, consultant-paid.
3. Mangalya shows the full price first.
4. Welfare Trust wording as above.

## Still blocked outside the code
Payment gateway account (and payouts to consultants need about ₹40 lakh yearly turnover on Razorpay, so manual payouts at first); GST treatment per module by a CA; refund and dispute rules as a money policy; UPI charges after October 2026 (secondary source, verify). Details: `docs/Critique/CRITIQUE-planned-money-governance.md`.

## Backlog: real blockers (owner, 2026-12-09: "leave that behind as backlog")
Parked until the outside blockers clear; do not build around them.
1. Ownership confirmed: Samaj-owned Section 8 company (lawyer and CA).
2. Payment gateway account; consultant payouts manual until turnover allows Razorpay Route.
3. GST treatment per module (CA).
4. Mangalya refund and dispute rules as a money policy (owner, with the lawyer).
5. Lawyer check that Counsel hides ratings for legal advice only, and whether prices may show there.
6. Not yet built, no blocker: Vyapar business plan, partner shop fees, lender referral fees, Milavn sponsors.

## Decision: buy billing, invoicing and refunds (owner, 2026-12-09)
Billing, GST invoices and refund execution come from an outside vendor, behind the one shared integrations utility every module already adapts to; the vendor itself is chosen later (backlog). Candidates to compare then: Razorpay (payments, subscriptions, invoices, refunds), Cashfree, and a billing tool such as Zoho Billing or Chargebee for GST invoices and recurring plans.

What stays ours: the plan catalogue and prices, who is entitled to what, the refund rules (for example Counsel's 100/50/0 by hours before), and our own ledger of what happened. What the vendor does: take the payment, issue the GST invoice, run the recurring charge, send the refund. Effect on the backlog: item 2 (gateway account) is now the vendor choice; item 3 (GST) is largely handled by the vendor's invoicing but a CA still confirms the rates; item 4 stays (the rules are ours).

## Decision: the books live outside (owner, 2026-12-09)
All money records and accounting (invoices, receipts, refunds, payouts, GST, ledgers, reports) are kept by the external application. ForKhatri stores only what it needs to run the product: which plan or booking an order belongs to, its status, and the vendor's reference id so the two can be matched. It is not the system of record for money and never produces accounts.

Consequences to apply when a vendor is chosen: (1) our own ledger tables (Counsel's money ledger, Vyapar and Mangalya order and tax columns) become a cache of vendor events, filled by the vendor's webhooks, not the source of truth; (2) the admin console money lens (critique C16) reads the vendor's dashboard or API instead of a ForKhatri report; (3) the member's "invoices" screen links to the vendor-issued invoice. Nothing is changed in code yet.
