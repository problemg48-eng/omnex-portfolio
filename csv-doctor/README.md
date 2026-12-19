# CSV Doctor

Profile, clean and report on a messy CSV with **zero dependencies** (Python 3.10+ standard library). Built for small-business exports from Google Sheets, Airtable, CRM dumps, or WhatsApp-shared order lists.

## What it checks

- Header hygiene — spaces, mixed case, symbols → suggests/stores `snake_case`
- Exact duplicate rows (after trimming invisible whitespace)
- Completely empty rows and columns with many blanks
- Stray/repeated whitespace in values
- Email columns: invalid shapes and mixed-case addresses
- Money-like columns (`$1,200.50`, `€900`, `-45`) reported as text and optionally normalised
- Column profile for every column: type guess, blanks, unique count, samples

## What `--clean` fixes (safe, deterministic only)

- trims and collapses whitespace
- snake_cases headers
- lowercases email columns
- strips currency symbols/commas from money-like columns
- drops exact duplicate rows and empty rows

It does **not** invent missing values, "fix" invalid emails, or normalise phone/date formats — those are flagged for a human decision. Always diff before replacing source data.

## Run

```bash
# tests
python3 -m unittest test_csv_doctor -v

# profile + report
python3 csv_doctor.py fixtures/dirty-clients.csv --out sample-report.md --json sample-report.json

# clean as well
python3 csv_doctor.py fixtures/dirty-clients.csv --clean sample-clean.csv --out sample-report.md --json sample-report.json
```

## Sample result on the fixture

10 rows in → duplicates, 1 completely empty row, 1 invalid email shape (`chinedu.eze@example`), 1 mixed-case email, 3 whitespace-broken cells, money stored as text. `--clean` trims, lowercases, strips symbols, drops the empty row and exact duplicates; report records before/after row counts and each issue found.

See `sample-report.md` for the full output.

## Where this fits a client

- Cleaning a lead/customer export before importing to a CRM or mail tool
- Reconciling monthly sales spreadsheets with duplicates and hand-typed phone/email data
- Pre-analysis QA before building a dashboard or automation on the file
