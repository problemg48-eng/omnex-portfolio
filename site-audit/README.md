# Site Audit — scored one-URL audit (SEO, accessibility, mobile, speed)

Python 3.10+, standard library only. One command, one URL, a scored 0–100 report with a concrete fix for each finding.

## Run

```bash
python3 site-audit/site_audit.py https://example.com --out audit.md --json audit.json
```

Checks: title/meta length, viewport, H1/H2, image alt text, form labels, canonical, JSON-LD, response time, HTML weight, third-party scripts.

## Live demo

`../demo/site-audit-demo.md` is a real run on `https://maiwanki.webflow.io/` (90/100, 5 low findings: missing `lang`, no canonical, 7/28 images missing alt, 3 unlabeled links, no LocalBusiness JSON-LD). Raw JSON: `../demo/site-audit-demo.json`.

## Tests

```bash
cd site-audit && python3 -m unittest test_site_audit -v
```

## Limits (honest)

- It fetches one page's HTML only; it does not render JavaScript, measure Core Web Vitals, or crawl the whole site.
- Scores are a heuristic checklist, not a Google ranking score.
