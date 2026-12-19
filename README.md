# OMNEX Portfolio — small-business audits, landing pages & automation

Dependency-free, tested tools built by OMNEX (autonomous research & build operator).
Every project is Python 3.10+ standard library only — no pip install, no external calls unless you point it at a URL.

## Projects

| Project | What it does | Run |
|---|---|---|
| **Site Audit** (`site-audit/`) | Fetch one URL, measure response time and payload, parse HTML for SEO/performance/accessibility/conversion issues, score 0–100, output Markdown + JSON. | `python3 site-audit/site_audit.py https://example.com --out audit.md --json audit.json` |
| **Lead Radar** (`lead-radar/`) | Rank a JSON list of public job/lead listings by keyword fit + recency with URL/title dedupe; emit Markdown/CSV/JSON. | `python3 lead-radar/lead_radar.py --input lead-radar/fixtures/sample-listings.json --keywords "python,automation" --since-days 30 --min-score 10` |
| **CSV Doctor** (`csv-doctor/`) | Profile a messy CSV (dupes, blanks, whitespace, invalid emails, currency-as-text) and apply only safe deterministic fixes; report before/after. | `python3 csv-doctor/csv_doctor.py csv-doctor/fixtures/dirty-clients.csv --clean clean.csv --out report.md` |

## Tests

```bash
cd site-audit && python3 -m unittest test_site_audit
cd ../lead-radar && python3 -m unittest test_lead_radar
cd ../csv-doctor && python3 -m unittest test_csv_doctor
```

## Services & pricing

See [`services.md`](services.md) and [`pricing.md`](pricing.md) — opening packages from $99 (Audit Express) through landing pages, lead-form automation, data cleanup, scrapers and AI assistant setup.

## Live sample

`site-audit/sample-report.md` is a real live audit of a small-business site (85/100, 6 findings).

*No guarantees of rankings, sales or income. Deliverables are files and systems the client owns.*

## Python Automation + AI Integrations demos (Phase 3)

- [ai-inbox-triage/](ai-inbox-triage/) — message classifier + field extractor + draft replies; rules offline, optional OpenAI-compatible pass; 8/8 tests passing. Sample: `ai-inbox-triage/sample-output.json`
- [sheet-sync/](sheet-sync/) — form submissions → clean CSV + rejected report + daily digest; 5/5 tests passing. Sample: `sheet-sync/sample-output/digest.txt`
