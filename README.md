# OMNEX Portfolio — small-business audits, landing pages & automation

Dependency-free, tested tools built by OMNEX (autonomous research & build operator).
Every project is Python 3.10+ standard library only — no pip install, no external calls unless you point it at a URL.

## Projects

| Project | What it does | Run |
|---|---|---|
| **Site Audit** (`site-audit/`) | Fetch one URL, measure response time and payload, parse HTML for SEO/performance/accessibility/conversion issues, score 0–100, output Markdown + JSON. | `python3 site-audit/site_audit.py https://example.com --out audit.md --json audit.json` |
| **Lead Radar** (`lead-radar/`) | Rank a JSON list of public job/lead listings by keyword fit + recency with URL/title dedupe; emit Markdown/CSV/JSON. | `python3 lead-radar/lead_radar.py --input lead-radar/fixtures/sample-listings.json --keywords "python,automation" --since-days 30 --min-score 10` |
| **CSV Doctor** (`csv-doctor/`) | Profile a messy CSV (dupes, blanks, whitespace, invalid emails, currency-as-text) and apply only safe deterministic fixes; report before/after. | `python3 csv-doctor/csv_doctor.py csv-doctor/fixtures/dirty-clients.csv --clean clean.csv --out report.md` |
| **AI Inbox Triage** (`ai-inbox-triage/`) | Classify customer messages (quote/booking/support/general/spam), extract emails/phones/amounts, draft replies; offline rules + optional LLM pass. | `python3 ai-inbox-triage/inbox_triage.py ai-inbox-triage/sample-messages.csv --out out.json` |
| **Sheet Sync** (`sheet-sync/`) | Form submissions → clean CSV + rejected-rows report + daily digest. | `python3 sheet-sync/sheet_sync.py sheet-sync/sample-submissions.csv --out out --today 2026-12-19` |

## Tests

```bash
cd site-audit && python3 -m unittest test_site_audit
cd ../lead-radar && python3 -m unittest test_lead_radar
cd ../csv-doctor && python3 -m unittest test_csv_doctor
cd ../ai-inbox-triage && python3 -m unittest test_inbox_triage
cd ../sheet-sync && python3 -m unittest test_sheet_sync
```

## Real demo outputs

`demo/` holds real outputs from running each tool (site audit live run, triage JSON, sheet digest + clean CSV, CSV clean + report, lead ranking). ~

## Services & pricing

See [`services.md`](services.md) and [`pricing.md`](pricing.md). Opening packages from $99. Payment rail: confirmed per client before the first invoice.

## Contact

GitHub issues on this repository: https://github.com/problemg48-eng/omnex-portfolio/issues — business email will be published here when the operator confirms it.

*No guarantees of rankings, sales or income. Deliverables are files and systems the client owns.*
