#!/usr/bin/env python3
"""Tests for lead_radar — run: python3 -m unittest test_lead_radar -v"""
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

import lead_radar as lr


class TestLeadRadar(unittest.TestCase):
    def setUp(self):
        self.listings = lr.load_listings(Path(__file__).parent / "fixtures" / "sample-listings.json")
        self.now = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)

    def test_load_and_dedupe_tracking_url_and_same_company_title(self):
        leads, dropped = lr.dedupe(self.listings)
        self.assertEqual(len(self.listings), 5)
        self.assertEqual(dropped, 1)  # Northwind duplicate via normalised URL + same title/company
        self.assertEqual(len(leads), 4)

    def test_norm_url_strips_www_and_query(self):
        a = lr.norm_url("https://www.Example.com/job/?utm_source=x&ref=y")
        b = lr.norm_url("https://example.com/job")
        self.assertEqual(a, b)

    def test_score_keyword_title_bonus_and_freshness(self):
        leads, _ = lr.dedupe(self.listings)
        northwind = next(l for l in leads if l.company == "Northwind Logistics")
        lr.score_lead(northwind, ["python", "automation"], self.now)
        # python hits title (+15), automation hits title (+15), fresh 2.2d => bonus 8*(1-2.2/30)=7.41
        self.assertGreaterEqual(northwind.score, 37)
        self.assertEqual(northwind.matched_keywords, ["automation", "python"])
        self.assertAlmostEqual(northwind.age_days, 2.1, delta=0.1)

    def test_old_listing_penalised(self):
        leads, _ = lr.dedupe(self.listings)
        old = next(l for l in leads if l.company == "Old Town Bakery")
        lr.score_lead(old, ["python"], self.now)
        self.assertLess(old.score, 0)

    def test_rank_orders_by_score(self):
        leads, _ = lr.rank(self.listings, ["python", "automation", "landing page", "scraper"], now=self.now)
        self.assertEqual(leads[0].company, "Northwind Logistics")
        self.assertEqual(leads[-1].company, "Old Town Bakery")

    def test_markdown_respects_min_score_and_escapes(self):
        leads, dropped = lr.rank(self.listings, ["python", "automation", "landing page", "scraper"], now=self.now)
        md = lr.to_markdown(leads, ["python"], dropped, min_score=15)
        self.assertIn("Northwind Logistics", md)
        self.assertNotIn("Old Town Bakery", md)
        self.assertIn("Ranked leads (3)", md)

    def test_cli_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "r.md"
            csvp = Path(d) / "l.csv"
            jsonp = Path(d) / "l.json"
            rc = lr.main([
                "--input", str(Path(__file__).parent / "fixtures" / "sample-listings.json"),
                "--keywords", "python,automation,landing page,scraper",
                "--since-days", "30", "--min-score", "10",
                "--out", str(out), "--csv", str(csvp), "--json", str(jsonp),
            ])
            self.assertEqual(rc, 0)
            self.assertTrue(out.exists() and csvp.exists() and jsonp.exists())
            data = json.loads(jsonp.read_text())
            self.assertEqual(data["count"], 3)
            self.assertEqual(data["leads"][0]["company"], "Northwind Logistics")

    def test_bad_input_returns_2(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "bad.json"
            bad.write_text('{"nope": 1}')
            rc = lr.main(["--input", str(bad), "--keywords", "x"])
            self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
