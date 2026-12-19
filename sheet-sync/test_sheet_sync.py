import json, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import sheet_sync as s

D = Path(__file__).parent

class SheetSyncTests(unittest.TestCase):
    def test_sample_end_to_end(self):
        with tempfile.TemporaryDirectory() as td:
            res = s.process(str(D / "sample-submissions.csv"), td, today="2026-12-19")
            self.assertEqual(res["rows_in"], 6)
            self.assertEqual(res["clean"], 3)          # 2 valid uniques + 1 formatted phone
            self.assertEqual(res["duplicates_skipped"], 1)
            self.assertEqual(res["rejected"], 2)
            self.assertIn("Daily enquiry digest — 2026-12-19", (Path(td) / "digest.txt").read_text())
            clean = list(__import__("csv").DictReader((Path(td) / "clean.csv").open()))
            self.assertEqual(clean[0]["contact"], "08031234567")
            self.assertEqual(clean[1]["contact"], "tom@example.com")

    def test_phone_normalization(self):
        r = s.normalize({"name": " A  B ", "contact": "+234 803-555-0100", "service": " Cleaning "})
        self.assertEqual(r["name"], "A B"); self.assertEqual(r["contact"], "+2348035550100"); self.assertEqual(r["service"], "cleaning")

    def test_validate_errors(self):
        self.assertTrue(s.validate({"name": "", "contact": "", "service": ""}))
        self.assertTrue(any("contact" in e for e in s.validate({"name": "A", "contact": "nope", "service": "x"})))
        self.assertEqual(s.validate({"name": "A", "contact": "a@b.co", "service": "x", "received_at": "2026-01-01T00:00:00+00:00"}), [])

    def test_dedupe_key_ignores_formatting(self):
        a = s.normalize({"name": "A", "contact": "0803 123 4567", "service": "Clean"}); b = s.normalize({"name": "B", "contact": "08031234567", "service": "clean"})
        self.assertEqual(s.dedupe_key(a), s.dedupe_key(b))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as td:
            cp = subprocess.run([sys.executable, str(D / "sheet_sync.py"), str(D / "sample-submissions.csv"), "--out", td], capture_output=True, text=True)
            self.assertEqual(cp.returncode, 0, cp.stderr)
            self.assertTrue((Path(td) / "summary.json").exists())

if __name__ == "__main__":
    unittest.main()
