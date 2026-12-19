# CSV Doctor report — `dirty-clients.csv`

Rows: **11** · Columns: **7** · Duplicate rows: **1** · Empty rows: **1**

## Columns

| column | from | kind | blank | unique | whitespace issues | invalid emails | sample |
|---|---|---|---|---|---|---|---|
| name | Name | text | 1/11 | 6 | 3 | 0 | Adaobi  Okafor, Adaobi  Okafor, Chinedu Eze |
| email | — | email | 1/11 | 8 | 0 | 1 | ADAOBI.OKAFOR@EXAMPLE.COM, adaobi.okafor@example.com, chinedu.eze@exam |
| phone | — | text | 1/11 | 6 | 0 | 0 | +234 801 555 0101, +234 801 555 0101, 0801-555-0102 |
| plan | — | text | 2/11 | 2 | 0 | 0 | Premium, Premium, Basic |
| monthly_fee | Monthly Fee | money | 2/11 | 2 | 0 | 0 | $1,200.50, $1,200.50, $500 |
| city | — | text | 3/11 | 4 | 0 | 0 | Lagos, Lagos, Abuja |
| notes | — | text | 4/11 | 4 | 0 | 0 | ok, ok, invalid email shape |

## Issues found

| # | Severity | Area | Finding | Fix |
|---|---|---|---|---|
| 1 | high | Duplicates | 1 exact duplicate row(s) after trimming invisible whitespace. | Drop duplicates before analysis or import. |
| 2 | high | Data quality | Column 'email' has 1 value(s) that are not valid email shapes. | Verify against source; remove or correct. |
| 3 | medium | Completeness | Column 'notes' is blank in 4/11 rows. | Decide if optional; fill from source or drop the column. |
| 4 | medium | Completeness | Column 'city' is blank in 3/11 rows. | Decide if optional; fill from source or drop the column. |
| 5 | medium | Rows | 1 completely empty row(s). | Delete empty rows. |
| 6 | low | Formatting | Column 'monthly_fee' looks numeric but carries currency symbols/commas. | Store numeric in a number field or strip symbols consistently. |
| 7 | low | Formatting | Column 'name' has 3 value(s) with stray/extra spaces. | Trim and collapse internal spaces. |
| 8 | low | Schema | Some column names have spaces/case/symbols. | Rename to snake_case for reliable imports and API mapping. |
| 9 | low | Data quality | Column 'email' has 2 mixed-case email(s). | Lowercase emails for matching/dedupe. |

## Cleaning applied

- Rows before: 11 → after: **8**
- Duplicate rows dropped: 2
- Empty rows dropped: 1
- Whitespace trimmed/collapsed, headers snake_cased, emails lowercased, currency symbols stripped from money-like columns.
- Not auto-changed: invalid emails, blank cells, phone formats, date formats — those need a human or source-owner decision.

## Method & limits

Standard-library CSV parsing only. Email validation is shape-based (no MX/SMTP check). Money detection is a heuristic (currency symbol + digits + separators). Always diff the cleaned file against the source before replacing anything.
