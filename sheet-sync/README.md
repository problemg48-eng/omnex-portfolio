# Sheet Sync — form submissions → clean CSV + daily enquiry digest

Python 3.10+, standard library only. No account, no network required.

## Run

```bash
python3 sheet-sync/sheet_sync.py sheet-sync/sample-submissions.csv --out sheet-sync-out --today 2026-12-19
```

Input: CSV with at least `name, contact, service` (extra columns kept). Output in `--out`:
- `clean.csv` — normalized, validated, deduped rows (import directly into Google Sheets/Excel).
- `rejected.json` — every bad row with the exact errors and original data.
- `digest.txt` — one-screen daily summary (counts per service + latest 10).
- `summary.json` — machine-readable counts.

Behaviour: trims/normalizes names, lowercases services, formats phones (keeps a leading `+` only if supplied), validates email-or-phone contact, skips duplicate contact+service, rejects rows with missing required fields.

## Tests

```bash
python3 -m unittest discover -s sheet-sync -v   # 5 tests, all passing
```

## Sample result

On the 6-row sample: 3 clean, 1 duplicate skipped, 2 rejected (missing name; invalid contact); digest generated (`sample-output/`).

## Limits (honest)

- CSV/digest only — no Google Sheets API call and no email sending in this repo. Those need the client's own credentials and are quoted separately.
- Dedupe key is contact + service: two genuinely separate jobs from the same contact for the same service on the same file collapse. For time-separated repeats, add a date column key (one-line change, documented in code).
