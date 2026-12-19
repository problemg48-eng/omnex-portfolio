# OMNEX — Service Portfolio & Price Card (first-client launch)

Operator-owned freelance services, built and evidenced by the three working portfolio projects in `../portfolio/`. Prices are deliberate opening quotes in **USD**, set from typical marketplace ranges for a newer freelancer with a working portfolio — they are a pricing plan, not a promise of income. Nothing on this page has been sent to a client.

## What can be delivered now (working artifacts, not slides)

1. **Site Audit + Fix List** — one URL, real fetch, scored 0–100, Markdown/JSON report: title/meta, viewport/mobile, headings, alt text, labels, canonical, structured data, response time, HTML weight, scripts.  
   Evidence: `portfolio/site-audit/` (tests + a live audit of `maiwanki.webflow.io` scoring 85/100 with 6 findings).
2. **Lead Radar** — rank a pile of public listings/leads by keyword fit + recency, dedupe by normalised URL and title+company, output Markdown/CSV/JSON.  
   Evidence: `portfolio/lead-radar/` (tests + sample report).
3. **CSV Doctor** — profile a messy spreadsheet, flag duplicates/blanks/whitespace/invalid emails/money-as-text, apply only safe deterministic fixes, report before/after.  
   Evidence: `portfolio/csv-doctor/` (tests + sample report + cleaned CSV).
4. **Browser / inbox / workflow automation** — the same tools used to build OMNEX's Gmail Operator plugin (5 MCP tools driving a signed-in inbox with explicit-confirmation send) and daily automated reporting. Expanded to clients as: landing-page/lead-form automations, scraper pipelines on public data, QA checks.

## Packages

| # | Package | Scope (what the client gets) | Opening price (USD) | Turnaround target |
|---|---|---|---|---|
| 1 | **Audit Express** | 1 URL audited with real fetch + prioritised fix list (Markdown + JSON), 20-min walkthrough on chat | **$99** | 2 business days |
| 2 | **Landing Page — Build** | 1 mobile-first page (home/hero, services, about, contact form), basic on-page SEO, form to email/Sheets, 1 revision round, handover doc | **$299** | 5–7 business days |
| 3 | **Landing Page — Fix** | Take the audit findings for 1 existing page: title/meta, headings, alt text, viewport, speed/weight cleanup, canonical/schema, form add-on; before/after audit report | **$199** | 4–6 business days |
| 4 | **Lead Form Automation** | Web form → Google Sheet/email/WhatsApp notification, validation, duplicate check, daily summary | **$249** setup | 3–5 business days |
| 5 | **Data Cleanup (CSV/Sheets)** | Profile + clean one export (≤50k rows), report of every issue/change, cleaned file + optional repeatable script | **$149** | 2–4 business days |
| 6 | **Custom Scraper / Data Pipeline** | One public, ToS-compliant source (or API): fetch, dedupe, score/filter, scheduled export to CSV/JSON/report; documented + tested | **$399** | 5–8 business days |
| 7 | **Workflow Automation (n8n-style)** | One workflow connecting 2–3 tools (e.g. form → sheet → email/CRM), error notification, handover notes | **$399** | 5–8 business days |
| 8 | **QA / Browser Automation** | 1 scripted user flow verified in a real browser with screenshot/trace evidence; rerunnable test script | **$349** | 4–7 business days |
| 9 | **AI Assistant / Document Q&A Setup** | Self-hosted assistant (Dify/Open-WebUI or equivalent) on operator's or client's hardware, 1 document source connected, access + backup notes | **$699** | 7–10 business days |
| 10 | **Care Plan (monthly)** | Up to 4 hours/month of fixes/monitoring/report refresh on work above; priority replies | **$249/mo** | ongoing |

### Rate card (for custom scopes)

- Standard build: **$35/hour** equivalent, quoted fixed-price per package above.  
- Quick fixes / consultation: **$30/hour**, prepaid blocks of 3 hours minimum.  
- Urgent (48h) delivery: **+30%** on the package price.
- Payment terms: **50% before start, 50% on delivery** (before handover of files); monthly care plans billed in advance. Payment rail must be confirmed by the operator before the first invoice.
- Revisions: one round included on build/fix packages; additional round at the hourly rate.
- Excluded: paid APIs/model usage, hosting/domain fees, third-party licence fees, content/photos unless quoted separately. Client owns the delivered files; reused generic components remain OMNEX portfolio pieces.

## Why these prices

- Small-business landing pages and technical audits typically sit in the **$150–$500** band; a single-page SEO/accessibility fix with a measured before/after report at **$99–$199** is an easy first paid step.
- Automation and scraping work is commonly quoted **$250–$800** per project at junior-to-mid freelancer rates; we open at the lower-middle end and raise after real paid deliveries.
- Recurring care plans at **$199–$399/month** for a few hours of small fixes give predictable revenue without promising results.
- All numbers are *pricing choices*; there is no client quote or revenue to report yet (ledger: received $0.00).

## First-contact offer ladder (low risk for the buyer)

1. **Free**: 1-page audit/outline (e.g., the real `maiwanki.webflow.io` audit; or a one-page layout outline for a prospect with no site).
2. **$99**: Audit Express with walkthrough.
3. **$199–$299**: Fix or build the landing page and deliver a second audit proving the change.
4. **$249 setup**: Lead Form Automation / data cleanup if the conversation moves to operations.
5. **$249/mo**: Care Plan after the first delivery works.

## Fit boundaries (stay honest)

- No guarantees of rankings, sales, or "guaranteed leads" — the deliverable is the page, form, report, or automation; the client owns results.
- Scraping/automation only on public sources whose terms allow it; no bypass of logins, CAPTCHAs or anti-bot protections, no spam lists.
- AI setup work is on documents the client has the right to use; model/API costs are the client's.
- If a job needs a licence or technology the operator has not worked with (e.g., Rails or Kotlin at senior level), say so and decline or quote a trial task instead.

## Portfolio links (publish these before outreach)

Currently local paths only — before any message goes out, host the three project READMEs and sample reports (e.g., a GitHub repo or a one-page site) and fill the `[Portfolio URL]` placeholders in the outreach drafts and proposals.
