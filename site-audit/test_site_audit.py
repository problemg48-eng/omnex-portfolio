#!/usr/bin/env python3
"""Tests for site_audit — run: python3 -m unittest test_site_audit -v"""
import http.server
import json
import tempfile
import threading
import unittest
from pathlib import Path

import site_audit as sa

GOOD_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Maiwanki Cleaning Services in Kano | Laundry & Rug Care</title>
  <meta name="description" content="Maiwanki offers premium laundry, dry cleaning, rug and upholstery cleaning plus home and commercial cleaning in Kano with pickup and delivery.">
  <link rel="canonical" href="http://127.0.0.1/good">
  <meta property="og:title" content="Maiwanki Cleaning">
  <meta property="og:image" content="/og.jpg">
  <script type="application/ld+json">{"@context":"https://schema.org","@type":"LocalBusiness","name":"Maiwanki"}</script>
</head>
<body>
  <h1>Cleaning services in Kano</h1>
  <h2>Laundry</h2>
  <img src="a.jpg" alt="Laundry room">
  <form><label for="phone">Phone</label><input id="phone" name="phone"></form>
  <a href="/book">Book pickup</a>
</body>
</html>"""

BAD_HTML = """<!doctype html>
<html>
<head><title>Home</title></head>
<body>
  <img src="one.jpg">
  <img src="two.jpg">
  <img src="three.jpg">
  <form><input name="name"><input name="email"></form>
  <a href="/x"><svg></svg></a>
</body>
</html>"""


class _Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/good":
            body = GOOD_HTML.encode()
            self.send_response(200)
        elif self.path == "/bad":
            body = BAD_HTML.encode()
            self.send_response(200)
        elif self.path.startswith("/big"):
            body = b"<html><body>" + (b"x" * 600_000) + b"</body></html>"
            self.send_response(200)
        else:
            body = b"not found"
            self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class TestSiteAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def url(self, path):
        return f"http://127.0.0.1:{self.port}{path}"

    def run_audit(self, path):
        res, body = sa.fetch(self.url(path))
        parser = sa.PageParser(base_netloc=f"127.0.0.1:{self.port}")
        parser.feed(body.decode())
        parser.close()
        info = parser.finish()
        issues, score = sa.audit(res, info)
        return res, info, issues, score

    def test_good_page_scores_high_and_parses_fields(self):
        res, info, issues, score = self.run_audit("/good")
        self.assertTrue(res.ok)
        self.assertEqual(info.title, "Maiwanki Cleaning Services in Kano | Laundry & Rug Care")
        self.assertEqual(info.h1, ["Cleaning services in Kano"])
        self.assertEqual(info.viewport, "width=device-width, initial-scale=1")
        self.assertEqual(info.jsonld_count, 1)
        self.assertTrue(info.og_title and info.og_image)
        self.assertEqual(info.inputs_without_label, 0)
        self.assertEqual(info.inputs_total, 1)
        self.assertEqual(info.images_missing_alt, 0)
        self.assertGreaterEqual(score, 90)
        codes = {i.code for i in issues}
        self.assertNotIn("missing_title", codes)
        self.assertNotIn("missing_meta_description", codes)
        self.assertNotIn("no_viewport", codes)

    def test_bad_page_reports_core_gaps(self):
        res, info, issues, score = self.run_audit("/bad")
        codes = {i.code for i in issues}
        for expected in ("short_title", "missing_meta_description", "no_viewport", "no_lang",
                         "missing_h1", "images_missing_alt", "unlabelled_inputs", "no_structured_data"):
            self.assertIn(expected, codes)
        self.assertLess(score, 80)
        self.assertEqual(info.images_missing_alt, 3)
        self.assertEqual(info.inputs_without_label, 2)

    def test_404_fails_with_fetch_failed(self):
        res, info, issues, score = self.run_audit("/missing")
        self.assertFalse(res.ok)
        self.assertEqual(score, 0)
        self.assertEqual(issues[0].code, "fetch_failed")

    def test_large_payload_flagged(self):
        res, info, issues, score = self.run_audit("/big")
        codes = {i.code for i in issues}
        self.assertIn("heavy_html", codes)

    def test_cli_writes_markdown_and_json(self):
        with tempfile.TemporaryDirectory() as d:
            md = Path(d) / "audit.md"
            js = Path(d) / "audit.json"
            rc = sa.main([self.url("/good"), "--out", str(md), "--json", str(js)])
            self.assertEqual(rc, 0)
            text = md.read_text()
            self.assertIn("# Site audit", text)
            self.assertIn("Score:", text)
            data = json.loads(js.read_text())
            self.assertTrue(data["ok"])
            self.assertGreaterEqual(data["score"], 90)
            self.assertIsInstance(data["issues"], list)

    def test_grade_thresholds(self):
        self.assertEqual(sa.grade(95), "A")
        self.assertEqual(sa.grade(82), "B")
        self.assertEqual(sa.grade(70), "C")
        self.assertEqual(sa.grade(60), "D")
        self.assertEqual(sa.grade(10), "F")


if __name__ == "__main__":
    unittest.main()
