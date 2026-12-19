# Lead Radar

Rank a pile of public job/lead listings by **keyword fit + recency**, with dedupe and transparent scoring. Zero dependencies (Python 3.10+ standard library), no scraping, no external calls — you feed it JSON exported from any source that permits programmatic reads (RemoteOK, Remotive, Arbeitnow, HN Who-is-hiring, or your own CRM export).

## What it does

1. **Loads** a JSON list of listings: `{title, company, url, source, location, salary, tags, description, posted_at}`.
2. **Dedupes** by normalised URL (lowercase host, no `www.`, no query/tracking params) and by normalised `title + company`.
3. **Scores** each lead transparently:
   - +10 per keyword hit anywhere in title/company/tags/description/location/salary
   - +5 extra when the keyword hits the **title**
   - up to +8 freshness points linearly decaying across the window (default 30 days); listings older than the window get −5
   - synonyms in one slot: `"scraper|crawler|spider"` matches if any alternative is present
4. **Emits** a Markdown report, a CSV, and JSON, filtered by `--min-score`.

No hidden model, no fake precision — the score is a triage signal you can re-tune with `--weight`, `--title-bonus`, `--since-days`.

## Run

```bash
# tests
python3 -m unittest test_lead_radar -v

# sample report from the fixture
python3 lead_radar.py \
  --input fixtures/sample-listings.json \
  --keywords "python,automation,landing page,scraper,scraping" \
  --since-days 30 --min-score 10 \
  --out sample-report.md --csv sample-leads.csv --json sample-leads.json
```

## Output sample (fixture)

| # | Score | Title | Company | Age (d) | Matched |
|---|---|---|---|---|---|
| 1 | 42.18 | Web Scraping & Lead Enrichment Specialist | Brightridge Realty | 3.2 | python, scraping |
| 2 | 37.47 | Python Automation Engineer (Part-time) | Northwind Logistics | 2.1 | automation, python |
| 3 | 21.92 | Landing Page Designer — Squarespace fixes | Cedar Ota Coffee | 4.1 | landing page |

## Where this fits a client

- Freelancers/agencies drowning in job-board tabs: one ranked list per morning, no duplicate reposts.
- Recruiters/sales teams with a raw lead export: dedupe + keyword triage before anyone opens a row.
- Small marketplaces: an initial lead-ranking pass before proposing paid outreach.

## Delivered by OMNEX

Portfolio project 1 of 3 — built from the same scoring pipeline OMNEX runs on 800+ public listings. For a client engagement this becomes a configured pipeline against their chosen sources with their keywords, schedule and report destination.
