#!/usr/bin/env python3
"""sheet-sync — form submissions -> validated, deduped CSV (Google Sheets/Excel compatible) + daily digest.
Stdlib only; no account or network needed. Optional webhook relay is described in README, not required."""
from __future__ import annotations
import argparse, csv, datetime as dt, json, re, sys
from pathlib import Path

REQUIRED = ("name", "contact", "service")
CONTACT_RE = re.compile(r"^(?:[\w.+-]+@[\w-]+\.[\w.-]+|\+?[\d][\d\s().-]{6,}\d)$")
PHONE_CLEAN = re.compile(r"[\s().-]")

def normalize(row: dict[str, str]) -> dict[str, str]:
    out = {k.strip().lower(): (v or "").strip() for k, v in row.items()}
    out["contact"] = out.get("contact", "").strip()
    out["name"] = " ".join(out.get("name", "").split())
    out["service"] = out.get("service", "").strip().lower()
    if CONTACT_RE.match(out["contact"].replace(" ", "")) and "@" not in out["contact"]:
        had_plus = out["contact"].strip().startswith("+")
        digits = PHONE_CLEAN.sub("", out["contact"]).lstrip("+")
        out["contact"] = ("+" if had_plus else "") + digits
    return out

def validate(row: dict[str, str]) -> list[str]:
    errs = [f"missing {k}" for k in REQUIRED if not row.get(k)]
    c = row.get("contact", "")
    if c and not CONTACT_RE.match(c.replace(" ", "")):
        errs.append("contact is neither an email nor a phone number")
    if not errs and "received_at" not in row:
        row["received_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    return errs

def dedupe_key(row: dict[str, str]) -> str:
    return (row.get("contact", "").lower().replace(" ", "").replace("-", "") + "|" + row.get("service", "").lower())

def process(input_path: str, out_dir: str, today: str | None = None) -> dict:
    src = Path(input_path)
    rows = []
    with src.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    clean, rejected, seen, dupes = [], [], set(), 0
    for i, raw in enumerate(rows, start=2):
        row = normalize(raw)
        errs = validate(row)
        if errs:
            rejected.append({"row": i, "errors": errs, "raw": raw})
            continue
        k = dedupe_key(row)
        if k in seen:
            dupes += 1
            continue
        seen.add(k)
        clean.append(row)
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    cols = sorted({c for r in clean for c in r} | {"name", "contact", "service"})
    order = ["received_at", "name", "contact", "service"] + [c for c in cols if c not in ("received_at", "name", "contact", "service")]
    with (out / "clean.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=order, extrasaction="ignore")
        w.writeheader(); w.writerows(clean)
    (out / "rejected.json").write_text(json.dumps(rejected, indent=2, ensure_ascii=False))
    today = today or dt.date.today().isoformat()
    counts: dict[str, int] = {}
    for r in clean:
        counts[r["service"]] = counts.get(r["service"], 0) + 1
    lines = [f"Daily enquiry digest — {today}", "", f"New enquiries: {len(clean)} | Duplicates skipped: {dupes} | Rejected: {len(rejected)}", ""]
    for svc, n in sorted(counts.items(), key=lambda x: -x[1]):
        lines.append(f"- {svc}: {n}")
    if clean:
        lines += ["", "Latest 10:"]
        for r in clean[-10:]:
            lines.append(f"- {r.get('received_at', '')[:10]} {r['name']} · {r['service']} · {r['contact']}")
    (out / "digest.txt").write_text("\n".join(lines) + "\n")
    summary = {"rows_in": len(rows), "clean": len(clean), "duplicates_skipped": dupes, "rejected": len(rejected), "out_dir": str(out)}
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    return summary

def main() -> int:
    ap = argparse.ArgumentParser(description="Validate, dedupe and export form submissions + daily digest.")
    ap.add_argument("input", help="CSV of form submissions (columns: name, contact, service, ...)")
    ap.add_argument("--out", default="sheet-sync-out")
    ap.add_argument("--today", default=None, help="Override date for the digest (YYYY-MM-DD)")
    a = ap.parse_args()
    s = process(a.input, a.out, a.today)
    print(json.dumps(s))
    return 0

if __name__ == "__main__":
    sys.exit(main())
