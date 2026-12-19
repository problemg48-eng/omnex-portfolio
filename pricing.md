# Service pricing — calculation and market reasoning

All figures USD. These are **opening quotes**, not achieved revenue. Ledger at time of writing: received $0.00, invoiced $0.00. Currency conversion, payment-processor fees (typically ~3–6% on card/PayPal/Wise transfers) and marketplace fees (often 10–20%) come out of the client price and should be added on top where the platform allows.

## 1. Basis and assumptions

- Operator: solo, remote, full toolbox (Python/Node/SQLite/web/LLM APIs/browser automation) with three tested portfolio projects but no track record of paid freelance invoices yet → price at the **lower-middle of typical marketplace ranges** for junior/mid freelancers, raise on repeat business.
- No fixed costs to cover (own machine, open-source stack, public APIs), so low prices are still profitable in cash terms; the scarce input is operator time.
- Prices are fixed-scope package quotes, not open-ended hours, to protect both sides.
- No promises of rankings, leads, or income; deliverables are files/systems/forms the client owns.

## 2. Time and effective-rate sanity check

| Package | Price | Estimated delivery effort | Implied effective rate |
|---|---|---|---|
| Audit Express (1 URL) | $99 | 1.5–2.5 h (run tool 1 min, verify 20 min, write/send walkthrough 1 h) | ~$40–65/h |
| Landing Page — Build | $299 | 5–7 h (design/write/build 4 h, form/test 1 h, revisions 1 h) | ~$43–60/h |
| Landing Page — Fix | $199 | 3–5 h (audit + targeted fixes + before/after report) | ~$40–66/h |
| Lead Form Automation | $249 | 3–5 h (form, validation, sheet/email notify, test) | ~$50–83/h |
| Data Cleanup (≤50k rows) | $149 | 2–4 h (profile, rule review, clean, report, handover) | ~$37–75/h |
| Custom Scraper / Pipeline | $399 | 6–10 h (source review/ToS, parser, dedupe, schedule, docs) | ~$40–66/h |
| Workflow Automation (2–3 tools) | $399 | 6–9 h (map flow, credentials, error handling, test, handover) | ~$44–66/h |
| QA / Browser Automation flow | $349 | 5–8 h (script flow, evidence, reruns doc) | ~$44–70/h |
| AI Assistant / Doc Q&A setup | $699 | 12–16 h (host, configure, ingest, access, backup doc) | ~$44–58/h |
| Care Plan | $249/mo | up to 4 h/mo | ~$62/h cap |

The implied rates sit above the $30/h quick-fix floor and below the $60–80/h typical mid-level freelance ceiling, in line with a first-client strategy: easy "yes" on the $99 entry, healthy margin on packages.

## 3. Market anchors (rules of thumb, not citations)

- Single landing pages for local businesses commonly quote in the **$150–$500** range on freelance marketplaces; template build with copy/SEO/forms justifies $199–$299 for a newer profile.
- Technical SEO/performance audits are commonly sold as a **$50–$250** stand-alone lead magnet; $99 is a low-friction first purchase.
- Python automation/scraping gigs commonly price **$250–$1,000** per project depending on complexity; $399 is deliberately in the entry band.
- Monthly maintenance/care plans commonly sit at **$150–$500/mo** for small businesses; $249/mo keeps ours below the top of the band.
- Hourly floor $30/h and urgent +30% are consistent with junior-to-mid freelance norms.

## 4. Offer ladder logic (expected account size per closed client)

| Step | Price | Typical next step |
|---|---|---|
| Free outline/audit summary | $0 | → Audit Express |
| Audit Express | $99 | → Landing Page Fix ($199) or Build ($299) |
| Fix/Build | $199–$299 | → Lead Form Automation ($249) or Care Plan ($249/mo) |
| Care Plan | $249/mo | renews; scope additions quoted at package rates |

One client who moves from audit → build → care plan is worth **$99 + $299 + $249/mo**. That is the realistic first-client target; nothing here is booked or promised.

## 5. Discount and risk rules

- No unpaid work beyond the free one-page outline/audit summary (time-boxed to ~20 minutes).
- 50% upfront on fixed-scope packages; final 50% before handover files. For the first client, a 25% starter is acceptable only after a paid trial task if trust is low.
- No refunds after final delivery handover except for an agreed rework round (one revision included).
- Client supplies photos/copy or pays for content; avoid scope creep on "quick changes" — log change requests against Care Plan hours or hourly rate.
- Taxes and payout-rail fees are the operator's responsibility; the operator confirms the payout rail before the first invoice.
