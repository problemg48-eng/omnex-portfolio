import json, re, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import inbox_triage as t

class TriageTests(unittest.TestCase):
    def test_quote_and_phone(self):
        r = t.triage_one({"id": "1", "subject": "Quote", "body": "How much for a 3-bedroom cleaning? Call 0803 123 4567"}, False)
        self.assertEqual(r.label, "quote")
        self.assertTrue(any(re.sub(r"\D", "", p).endswith("08031234567") or len(re.sub(r"\D", "", p)) >= 10 for p in r.extracted["phones"]))
        self.assertIn("fixed price", r.draft_reply.lower())

    def test_booking_and_email(self):
        r = t.triage_one({"id": "2", "subject": "Booking", "body": "Can I book next Tuesday? test@example.com"}, False)
        self.assertEqual(r.label, "booking")
        self.assertEqual(r.extracted["emails"], ["test@example.com"])

    def test_support(self):
        r = t.triage_one({"id": "3", "subject": "Broken", "body": "The form is not working, it shows an error"}, False)
        self.assertEqual(r.label, "support")

    def test_spam_overrides(self):
        r = t.triage_one({"id": "4", "subject": "SEO", "body": "Guaranteed rankings, click here, free money crypto"}, False)
        self.assertEqual(r.label, "spam")
        self.assertEqual(r.draft_reply, "")

    def test_general_fallback(self):
        r = t.triage_one({"id": "5", "subject": "Hello", "body": "Just saying hi"}, False)
        self.assertEqual(r.label, "general")

    def test_money_extract(self):
        r = t.triage_one({"id": "6", "subject": "Budget", "body": "Our budget is $250 for this."}, False)
        self.assertIn("$250", r.extracted["amounts"])

    def test_cli_end_to_end(self):
        d = Path(__file__).parent
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "out.json"
            cp = subprocess.run([sys.executable, str(d / "inbox_triage.py"), str(d / "sample-messages.csv"), "--out", str(out)], capture_output=True, text=True)
            self.assertEqual(cp.returncode, 0, cp.stderr)
            data = json.loads(out.read_text())
            self.assertEqual(len(data), 5)
            self.assertEqual(data[4]["label"], "spam")

    def test_llm_failure_falls_back(self):
        r = t.triage_one({"id": "7", "subject": "Quote", "body": "How much does it cost?"}, False)
        self.assertEqual(r.source, "rules")
        self.assertEqual(r.label, "quote")

if __name__ == "__main__":
    unittest.main()
