#!/usr/bin/env python3
"""Lead Radar — rank public job/lead listings by keyword fit and recency.

Standard library only (Python 3.10+). No network required: reads JSON exported
from any public API (RemoteOK, Remotive, Arbeitnow, HN Who-is-hiring, or your
own CRM export). Dedupes, scores, and writes Markdown + CSV reports.

Usage:
  python3 lead_radar.py --input sample-listings.json --keywords "python,automation,scraper" \
      --since-days 30 --min-score 15 --out report.md --csv leads.csv --json leads.json
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from dataclasses import dataclass, asdict, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlparse, urlunparse


# ---------- normalisation ----------

def norm_url(url: str) -> str:
    """Canonical form used as the dedupe key: lowercase host, no tracking params."""
    if not url:
        return ""
    u = urlparse(url.strip())
    host = u.netloc.lower().removeprefix("www.")
    path = u.path.rstrip("/") or "/"
    return urlunparse(("https", host, path, "", "", ""))


def norm_key(title: str, company: str) -> str:
    drop = set("a an the and or of for to in on with - – — / , . ( )".split())
    words = [w for w in "".join(c if c.isalnum() else " " for c in f"{title} {company}".lower()).split() if w not in drop]
    return " ".join(words)


def parse_date(value: str | None) -> datetime | None:
    if not value:
        return None
    s = str(value).strip()
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(s, fmt)
            return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return None


# ---------- scoring ----------

@dataclass
class Lead:
    title: str
    company: str = ""
    url: str = ""
    source: str = ""
    location: str = ""
    salary: str = ""
    tags: list[str] = field(default_factory=list)
    description: str = ""
    posted_at: str = ""
    score: float = 0.0
    matched_keywords: list[str] = field(default_factory=list)
    age_days: float | None = None


def keyword_hit(text: str, keyword: str, extra_terms: Iterable[str] = ()) -> bool:
    """Case-insensitive phrase match; a multi-word keyword hits when all words appear."""
    hay = text.lower()
    terms = [t for t in (keyword.lower().strip(),) if t] + [t.lower().strip() for t in extra_terms if t]
    for term in terms:
        if " " in term:
            if all(w in hay for w in term.split()):
                return True
        elif term in hay:
            return True
    return False


def score_lead(lead: Lead, keywords: list[str], now: datetime, weight: float = 10.0,
               freshness_days: float = 30.0, title_bonus: float = 5.0) -> Lead:
    """Transparent score: keyword hits (title weighted) + linear freshness decay."""
    text = " ".join([lead.title, lead.company, lead.description, " ".join(lead.tags), lead.salary, lead.location])
    hits: list[str] = []
    for kw in keywords:
        terms = [t.strip() for t in kw.split("|") if t.strip()]
        if title_hit := any(keyword_hit(lead.title, t) for t in terms or [kw]):
            hits.append(kw)
            lead.score += weight + title_bonus
        elif keyword_hit(text, kw, extra_terms=[]):
            hits.append(kw)
            lead.score += weight
        # multi-word alternatives ("python|py") handled by keyword_hit above on the full kw string
    lead.matched_keywords = sorted(set(hits))
    dt = parse_date(lead.posted_at)
    if dt is not None:
        age = max(0.0, (now - dt).total_seconds() / 86400.0)
        lead.age_days = round(age, 1)
        if age <= freshness_days:
            lead.score += round(8.0 * (1.0 - age / freshness_days), 2)
        else:
            lead.score -= 5.0
    lead.score = round(lead.score, 2)
    return lead


# ---------- loading / dedupe ----------

def load_listings(path: Path) -> list[dict[str, Any]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        for key in ("listings", "jobs", "data"):
            if isinstance(raw.get(key), list):
                raw = raw[key]
                break
        else:
            raise ValueError("input JSON object must contain a 'listings', 'jobs' or 'data' list")
    if not isinstance(raw, list):
        raise ValueError("input JSON must be a list of listing objects")
    out = []
    for item in raw:
        if not isinstance(item, dict) or not item.get("title"):
            continue
        tags = item.get("tags") or item.get("keywords") or []
        if isinstance(tags, str):
            tags = [t.strip() for t in tags.replace(";", ",").split(",") if t.strip()]
        out.append({
            "title": str(item.get("title", "")).strip(),
            "company": str(item.get("company", "")).strip(),
            "url": str(item.get("url", "")).strip(),
            "source": str(item.get("source", "")).strip(),
            "location": str(item.get("location", "")).strip(),
            "salary": str(item.get("salary", "") or "").strip(),
            "tags": [str(t) for t in tags],
            "description": str(item.get("description", "") or "").strip(),
            "posted_at": str(item.get("posted_at") or item.get("date") or item.get("created_at") or "").strip(),
        })
    return out


def dedupe(listings: list[dict[str, Any]]) -> tuple[list[Lead], int]:
    seen_urls: set[str] = set()
    seen_keys: set[str] = set()
    out: list[Lead] = []
    dropped = 0
    for item in listings:
        nu = norm_url(item["url"])
        nk = norm_key(item["title"], item["company"])
        if (nu and nu in seen_urls) or (nk and nk in seen_keys):
            dropped += 1
            continue
        if nu:
            seen_urls.add(nu)
        if nk:
            seen_keys.add(nk)
        tags = item.get("tags") or []
        out.append(Lead(
            title=item["title"], company=item["company"], url=item["url"], source=item["source"],
            location=item["location"], salary=item["salary"], tags=list(tags),
            description=item["description"], posted_at=item["posted_at"],
        ))
    return out, dropped


def parse_keywords(value: str) -> list[str]:
    return [k.strip() for k in value.split(",") if k.strip()]


def rank(listings: list[dict[str, Any]], keywords: list[str], now: datetime | None = None,
         weight: float = 10.0, freshness_days: float = 30.0, title_bonus: float = 5.0) -> tuple[list[Lead], int]:
    now = now or datetime.now(timezone.utc)
    leads, dropped = dedupe(listings)
    for lead in leads:
        score_lead(lead, keywords, now, weight=weight, freshness_days=freshness_days, title_bonus=title_bonus)
    leads.sort(key=lambda l: (-l.score, l.age_days if l.age_days is not None else 1e9, l.title))
    return leads, dropped


# ---------- output ----------

def md_escape(s: str) -> str:
    return str(s or "").replace("|", "\\|").replace("\n", " ").strip()


def to_markdown(leads: list[Lead], keywords: list[str], dropped: int, min_score: float) -> str:
    lines = [
        "# Lead Radar report",
        "",
        f"- Input listings (after drop of {dropped} duplicates): **{len(leads) + 0}** considered",
        f"- Keywords: `{', '.join(keywords)}`",
        f"- Minimum score: **{min_score:g}** · Minimum score includes 10 points per keyword hit (5 extra if in the title) and up to 8 freshness points (30-day window).",
        "",
    ]
    kept = [l for l in leads if l.score >= min_score]
    lines.append(f"## Ranked leads ({len(kept)})")
    lines.append("")
    lines.append("| # | Score | Title | Company | Source | Age (d) | Matched | URL |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for i, l in enumerate(kept, 1):
        age = "—" if l.age_days is None else f"{l.age_days:g}"
        lines.append(f"| {i} | {l.score:g} | {md_escape(l.title)} | {md_escape(l.company)} | {md_escape(l.source)} | {age} | {md_escape(', '.join(l.matched_keywords))} | {l.url} |")
    lines.append("")
    if not kept:
        lines.append("_No listing reached the minimum score — lower --min-score or add keywords._")
        lines.append("")
    return "\n".join(lines)


def write_csv(leads: list[Lead], path: Path, min_score: float) -> int:
    fields = ["score", "title", "company", "source", "url", "location", "salary", "posted_at", "age_days", "matched_keywords", "tags"]
    kept = [l for l in leads if l.score >= min_score]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for l in kept:
            row = asdict(l)
            row["tags"] = "; ".join(row["tags"])
            row["matched_keywords"] = "; ".join(row["matched_keywords"])
            w.writerow({k: row.get(k, "") for k in fields})
    return len(kept)


def write_json(leads: list[Lead], path: Path, min_score: float) -> int:
    kept = [asdict(l) for l in leads if l.score >= min_score]
    path.write_text(json.dumps({"count": len(kept), "leads": kept}, indent=2, ensure_ascii=False), encoding="utf-8")
    return len(kept)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Rank public job/lead listings by keyword fit + recency.")
    ap.add_argument("--input", required=True, type=Path, help="JSON file: list of listings (or {listings:[...]})")
    ap.add_argument("--keywords", required=True, help="comma-separated keyword phrases; use 'a|b' for synonyms in one slot")
    ap.add_argument("--since-days", type=float, default=30.0, help="freshness window in days (default 30)")
    ap.add_argument("--min-score", type=float, default=0.0)
    ap.add_argument("--weight", type=float, default=10.0, help="points per keyword hit")
    ap.add_argument("--title-bonus", type=float, default=5.0)
    ap.add_argument("--out", type=Path, help="Markdown report path")
    ap.add_argument("--csv", type=Path, help="CSV output path")
    ap.add_argument("--json", type=Path, dest="json_out", help="JSON output path")
    args = ap.parse_args(argv)

    try:
        listings = load_listings(args.input)
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    keywords = parse_keywords(args.keywords)
    if not keywords:
        print("error: --keywords is empty", file=sys.stderr)
        return 2

    leads, dropped = rank(listings, keywords, weight=args.weight, freshness_days=args.since_days, title_bonus=args.title_bonus)
    kept = [l for l in leads if l.score >= args.min_score]
    md = to_markdown(leads, keywords, dropped, args.min_score)
    if args.out:
        args.out.write_text(md, encoding="utf-8")
    if args.csv:
        write_csv(leads, args.csv, args.min_score)
    if args.json_out:
        write_json(leads, args.json_out, args.min_score)

    print(f"listings={len(listings)} duplicates_dropped={dropped} ranked={len(leads)} kept={len(kept)} (min_score={args.min_score:g})")
    for l in kept[:10]:
        print(f"  {l.score:6.2f}  {l.title[:60]:60}  {l.company[:28]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
