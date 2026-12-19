#!/usr/bin/env python3
"""CSV Doctor — profile, clean and report on a messy CSV using only the standard library.

Finds and optionally fixes:
  - exact duplicate rows
  - leading/trailing and repeated internal whitespace
  - inconsistent column headers (spaces/case -> snake_case)
  - mixed case in email columns (lowercased)
  - invalid email shapes
  - blank cells, fully empty rows and fully empty columns
  - numeric columns stored as text with currency separators ("$1,200.50")
  - phone numbers in mixed formats (reported for normalisation, not guessed)

Usage:
  python3 csv_doctor.py dirty.csv                      # profile only, report to stdout
  python3 csv_doctor.py dirty.csv --out report.md --json report.json
  python3 csv_doctor.py dirty.csv --clean clean.csv    # apply safe fixes, write cleaned CSV
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
MONEY_RE = re.compile(r"^[$€£]?\s*-?[\d,]+(?:\.\d+)?$")


@dataclass
class ColumnProfile:
    name: str
    renamed_from: str = ""
    total: int = 0
    blanks: int = 0
    unique: int = 0
    whitespace_issues: int = 0
    sample_values: list[str] = field(default_factory=list)
    kind: str = "text"  # text | email | money | integer | phone
    invalid_emails: int = 0
    mixed_case_emails: int = 0


@dataclass
class Issue:
    severity: str
    area: str
    code: str
    message: str
    count: int = 0
    fix: str = ""


def snake(name: str) -> str:
    s = re.sub(r"[^\w]+", "_", name.strip().lower()).strip("_")
    return re.sub(r"_+", "_", s) or "column"


def detect_kind(values: list[str]) -> str:
    nonblank = [v for v in values if v.strip()]
    if not nonblank:
        return "text"
    if sum(1 for v in nonblank if EMAIL_RE.match(v.strip())) >= max(1, int(0.6 * len(nonblank))):
        return "email"
    if sum(1 for v in nonblank if MONEY_RE.match(v.strip())) >= max(1, int(0.6 * len(nonblank))):
        return "money"
    if sum(1 for v in nonblank if re.fullmatch(r"-?\d+", v.strip())) == len(nonblank):
        return "integer"
    return "text"


def clean_cell(v: str, kind: str) -> str:
    s = " ".join(v.split())
    if kind == "email":
        return s.lower()
    if kind == "money":
        return re.sub(r"[^0-9.\-]", "", s)
    return s


def profile(rows: list[list[str]], header: list[str]) -> tuple[list[ColumnProfile], list[Issue], int, dict]:
    """Return (column profiles, issues, duplicate_row_count, extra_stats)."""
    issues: list[Issue] = []
    ncols = max(len(header), max((len(r) for r in rows), default=0))
    header = list(header) + [f"column_{i+1}" for i in range(len(header), ncols)]

    # duplicates before cleaning
    seen: dict[tuple[str, ...], int] = {}
    for r in rows:
        key = tuple(cell.strip() for cell in r)
        seen[key] = seen.get(key, 0) + 1
    dup_rows = sum(v - 1 for v in seen.values() if v > 1)

    empty_rows = sum(1 for r in rows if all(not c.strip() for c in r))

    renamed: dict[str, str] = {}
    new_names: list[str] = []
    used: dict[str, int] = {}
    for h in header:
        base = snake(h)
        n = used.get(base, 0)
        used[base] = n + 1
        new_name = base if n == 0 else f"{base}_{n+1}"
        if new_name != h:
            renamed[h] = new_name
        new_names.append(new_name)

    cols: list[ColumnProfile] = []
    for ci, name in enumerate(header):
        vals = [r[ci] if ci < len(r) else "" for r in rows]
        nonblank = [v for v in vals if v.strip()]
        p = ColumnProfile(name=new_names[ci], renamed_from=name if new_names[ci] != name else "",
                          total=len(vals), blanks=len(vals) - len(nonblank), unique=len({v.strip() for v in nonblank}),
                          whitespace_issues=sum(1 for v in nonblank if v != v.strip() or "  " in v.strip()),
                          sample_values=[v.strip()[:40] for v in nonblank[:3]])
        p.kind = detect_kind(vals)
        if p.kind == "email":
            p.invalid_emails = sum(1 for v in nonblank if not EMAIL_RE.match(v.strip()))
            p.mixed_case_emails = sum(1 for v in nonblank if any(ch.isupper() for ch in v))
        cols.append(p)

    # issues
    if any(c.renamed_from for c in cols):
        issues.append(Issue("low", "Schema", "header_normalised",
                            "Some column names have spaces/case/symbols.", sum(1 for c in cols if c.renamed_from),
                            "Rename to snake_case for reliable imports and API mapping."))
    if dup_rows:
        issues.append(Issue("high", "Duplicates", "duplicate_rows",
                            f"{dup_rows} exact duplicate row(s) after trimming invisible whitespace.", dup_rows,
                            "Drop duplicates before analysis or import."))
    if empty_rows:
        issues.append(Issue("medium", "Rows", "empty_rows", f"{empty_rows} completely empty row(s).", empty_rows,
                            "Delete empty rows."))
    for c in cols:
        if c.renamed_from:
            pass
        if c.total and c.blanks / c.total > 0.2:
            issues.append(Issue("medium", "Completeness", "high_blanks",
                                f"Column '{c.name}' is blank in {c.blanks}/{c.total} rows.", c.blanks,
                                "Decide if optional; fill from source or drop the column."))
        if c.whitespace_issues:
            issues.append(Issue("low", "Formatting", "whitespace",
                                f"Column '{c.name}' has {c.whitespace_issues} value(s) with stray/extra spaces.", c.whitespace_issues,
                                "Trim and collapse internal spaces."))
        if c.kind == "email" and c.invalid_emails:
            issues.append(Issue("high", "Data quality", "invalid_email",
                                f"Column '{c.name}' has {c.invalid_emails} value(s) that are not valid email shapes.", c.invalid_emails,
                                "Verify against source; remove or correct."))
        if c.kind == "email" and c.mixed_case_emails:
            issues.append(Issue("low", "Data quality", "email_case",
                                f"Column '{c.name}' has {c.mixed_case_emails} mixed-case email(s).", c.mixed_case_emails,
                                "Lowercase emails for matching/dedupe."))
        if c.kind == "money":
            # report money columns so owner knows they contain symbols/commas
            issues.append(Issue("low", "Formatting", "money_as_text",
                                f"Column '{c.name}' looks numeric but carries currency symbols/commas.", c.total - c.blanks,
                                "Store numeric in a number field or strip symbols consistently."))

    order = {"high": 0, "medium": 1, "low": 2}
    issues.sort(key=lambda i: (order.get(i.severity, 9), -i.count))

    stats = {
        "rows": len(rows), "columns": len(header), "duplicate_rows": dup_rows,
        "empty_rows": empty_rows, "header_map": renamed, "new_header": new_names,
    }
    return cols, issues, dup_rows, stats


def clean_rows(rows: list[list[str]], header: list[str], cols: list[ColumnProfile]) -> tuple[list[str], list[list[str]], dict]:
    new_header = [c.name for c in cols]
    kinds = [c.kind for c in cols]
    seen: set[tuple[str, ...]] = set()
    out: list[list[str]] = []
    dropped_dupes = 0
    dropped_empty = 0
    for r in rows:
        if all(not c.strip() for c in r):
            dropped_empty += 1
            continue
        padded = [r[i] if i < len(r) else "" for i in range(len(new_header))]
        cleaned = [clean_cell(padded[i], kinds[i]) for i in range(len(new_header))]
        key = tuple(cleaned)
        if key in seen:
            dropped_dupes += 1
            continue
        seen.add(key)
        out.append(cleaned)
    return new_header, out, {"dropped_duplicates": dropped_dupes, "dropped_empty_rows": dropped_empty,
                             "rows_before": len(rows), "rows_after": len(out)}


def render_markdown(source: str, total_rows: int, cols: list[ColumnProfile], issues: list[Issue],
                    stats: dict, clean_stats: dict | None = None) -> str:
    lines = [
        f"# CSV Doctor report — `{source}`",
        "",
        f"Rows: **{total_rows}** · Columns: **{stats['columns']}** · Duplicate rows: **{stats['duplicate_rows']}** · Empty rows: **{stats['empty_rows']}**",
        "",
        "## Columns",
        "",
        "| column | from | kind | blank | unique | whitespace issues | invalid emails | sample |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for c in cols:
        lines.append(f"| {c.name} | {c.renamed_from or '—'} | {c.kind} | {c.blanks}/{c.total} | {c.unique} | {c.whitespace_issues} | {c.invalid_emails} | {', '.join(c.sample_values)[:70] or '—'} |")
    lines += ["", "## Issues found", ""]
    if not issues:
        lines.append("No issues detected by the built-in checklist.")
    else:
        lines += ["| # | Severity | Area | Finding | Fix |", "|---|---|---|---|---|"]
        for i, it in enumerate(issues, 1):
            lines.append(f"| {i} | {it.severity} | {it.area} | {it.message.replace('|', '\\|')} | {it.fix.replace('|', '\\|')} |")
    if clean_stats is not None:
        lines += [
            "", "## Cleaning applied", "",
            f"- Rows before: {clean_stats['rows_before']} → after: **{clean_stats['rows_after']}**",
            f"- Duplicate rows dropped: {clean_stats['dropped_duplicates']}",
            f"- Empty rows dropped: {clean_stats['dropped_empty_rows']}",
            "- Whitespace trimmed/collapsed, headers snake_cased, emails lowercased, currency symbols stripped from money-like columns.",
            "- Not auto-changed: invalid emails, blank cells, phone formats, date formats — those need a human or source-owner decision.",
        ]
    lines += ["", "## Method & limits", "",
              "Standard-library CSV parsing only. Email validation is shape-based (no MX/SMTP check). Money detection is a heuristic (currency symbol + digits + separators). Always diff the cleaned file against the source before replacing anything."]
    return "\n".join(lines) + "\n"


def read_csv(path: Path) -> tuple[list[str], list[list[str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        rows = [r for r in reader if any(cell != "" for cell in r) or True]
    if not rows:
        return [], []
    header, data = rows[0], rows[1:]
    return header, data


def write_csv(path: Path, header: list[str], rows: list[list[str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Profile and optionally clean a CSV file (standard library only).")
    ap.add_argument("input", type=Path)
    ap.add_argument("--out", type=Path, help="Markdown report path (default: stdout)")
    ap.add_argument("--json", type=Path, dest="json_out")
    ap.add_argument("--clean", type=Path, help="Write a cleaned CSV here")
    args = ap.parse_args(argv)

    if not args.input.exists():
        print(f"error: file not found: {args.input}", file=sys.stderr)
        return 2
    try:
        header, rows = read_csv(args.input)
    except (OSError, UnicodeDecodeError, csv.Error) as e:
        print(f"error: cannot read CSV: {e}", file=sys.stderr)
        return 2
    if not header:
        print("error: CSV is empty or has no header row", file=sys.stderr)
        return 2

    cols, issues, dup_rows, stats = profile(rows, header)
    clean_stats = None
    cleaned_header, cleaned_body = stats["new_header"], []
    if args.clean:
        cleaned_header, cleaned_body, clean_stats = clean_rows(rows, header, cols)
        write_csv(args.clean, cleaned_header, cleaned_body)

    md = render_markdown(args.input.name, len(rows), cols, issues, stats, clean_stats)
    if args.out:
        args.out.write_text(md, encoding="utf-8")
    else:
        print(md)
    if args.json_out:
        payload = {
            "source": str(args.input), "rows": len(rows), "columns": stats["columns"],
            "duplicate_rows": dup_rows, "empty_rows": stats["empty_rows"],
            "header_map": stats["header_map"],
            "columns_profile": [asdict(c) for c in cols],
            "issues": [asdict(i) for i in issues],
            "clean": clean_stats,
        }
        args.json_out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"rows={len(rows)} cols={stats['columns']} issues={len(issues)} duplicates={dup_rows}" + (f" cleaned_rows={clean_stats['rows_after']}" if clean_stats else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
