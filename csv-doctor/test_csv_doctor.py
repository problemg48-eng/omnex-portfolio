#!/usr/bin/env python3
"""Tests for csv_doctor — run: python3 -m unittest test_csv_doctor -v"""
import csv
import json
import tempfile
import unittest
from pathlib import Path

import csv_doctor as cd

FIXTURE = Path(__file__).parent / "fixtures" / "dirty-clients.csv"


class TestCsvDoctor(unittest.TestCase):
    def test_profile_detects_dupes_empty_rows_whitespace_emails_money(self):
        header, rows = cd.read_csv(FIXTURE)
        cols, issues, dup_rows, stats = cd.profile(rows, header)
        codes = {i.code for i in issues}
        self.assertEqual(len(rows), 11)
        self.assertEqual(dup_rows, 1)  # exact duplicate pair (Musa); Adaobi pair becomes duplicate only after email lowercasing
        # header cleaned
        self.assertEqual(stats["new_header"][0], "name")
        self.assertEqual(stats["new_header"][4], "monthly_fee")
        self.assertIn("monthly_fee", stats["new_header"])
        self.assertIn("header_normalised", codes)
        self.assertIn("invalid_email", codes)
        self.assertIn("money_as_text", codes)
        self.assertIn("empty_rows", codes)

    def test_kinds_and_invalid_email_count(self):
        header, rows = cd.read_csv(FIXTURE)
        cols, issues, dup_rows, stats = cd.profile(rows, header)
        by = {c.name: c for c in cols}
        self.assertEqual(by["email"].kind, "email")
        self.assertEqual(by["monthly_fee"].kind, "money")
        self.assertEqual(by["email"].invalid_emails, 1)  # chinedu.eze@example
        self.assertEqual(by["email"].mixed_case_emails, 2)  # ADAOBI.OKAFOR@ + Ngozi.Bello@
        self.assertEqual(by["name"].whitespace_issues, 3)  # "Adaobi  Okafor " x2, "  Ngozi   Bello"

    def test_clean_trims_lowercases_emails_strips_money_dedupes_and_empty(self):
        header, rows = cd.read_csv(FIXTURE)
        cols, issues, dup_rows, stats = cd.profile(rows, header)
        new_header, cleaned, cs = cd.clean_rows(rows, header, cols)
        self.assertEqual(new_header[0], "name")
        self.assertLess(cs["rows_after"], cs["rows_before"])
        self.assertEqual(cs["dropped_duplicates"], 2)
        self.assertEqual(cs["dropped_empty_rows"], 1)
        names = [r[0] for r in cleaned]
        self.assertIn("Adaobi Okafor", names)
        self.assertNotIn("  Ngozi   Bello", names)
        emails = [r[1] for r in cleaned]
        self.assertIn("adaobi.okafor@example.com", emails)
        fees = [r[4] for r in cleaned]
        self.assertTrue(all("$" not in f and "," not in f for f in fees))

    def test_cli_clean_writes_csv_and_reports(self):
        with tempfile.TemporaryDirectory() as d:
            clean = Path(d) / "clean.csv"
            md = Path(d) / "report.md"
            js = Path(d) / "report.json"
            rc = cd.main([str(FIXTURE), "--out", str(md), "--json", str(js), "--clean", str(clean)])
            self.assertEqual(rc, 0)
            self.assertTrue(clean.exists())
            with clean.open(newline="", encoding="utf-8") as f:
                out_rows = list(csv.reader(f))
            self.assertEqual(out_rows[0][0], "name")
            self.assertEqual(len(out_rows) - 1, 8)
            self.assertIn("# CSV Doctor report", md.read_text())
            data = json.loads(js.read_text())
            self.assertEqual(data["rows"], 11)
            self.assertGreaterEqual(data["clean"]["rows_before"], data["clean"]["rows_after"])

    def test_missing_file_returns_2(self):
        self.assertEqual(cd.main(["/nonexistent/nope.csv"]), 2)

    def test_empty_csv_returns_2(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "empty.csv"
            p.write_text("")
            self.assertEqual(cd.main([str(p)]), 2)


if __name__ == "__main__":
    unittest.main()
