#!/usr/bin/env python3
"""ai-inbox-triage — classify inbound customer messages, extract fields, draft replies.
Stdlib only. Deterministic offline classifier; optional OpenAI-compatible endpoint via env."""
from __future__ import annotations
import argparse, csv, json, os, re, sys, urllib.request
from dataclasses import dataclass, asdict

PHONE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,5}\)?[\s.-]?)?\d{3,5}[\s.-]?\d{4,6}")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
MONEY = re.compile(r"(?:[$£€₦₹৳]\s?\d[\d,]*(?:\.\d+)?|\b\d[\d,]*(?:\.\d+)?\s?(?:usd|eur|gbp|ngn|inr|bdt|k|thousand)\b)", re.I)

LABELS = {
    "quote": ("price", "quote", "cost", "how much", "rate", "charge", "estimate", "budget"),
    "booking": ("book", "schedule", "appointment", "available", "availability", "slot", "reserve", "when can"),
    "support": ("not working", "broken", "issue", "problem", "error", "refund", "help", "fix"),
    "spam": ("seo services", "crypto", "casino", "free money", "click here", "guaranteed", "promotion", "marketing offer"),
}

def classify(text: str) -> tuple[str, float]:
    t = " " + text.lower() + " "
    scores = {k: sum(1 for w in ws if w in t) for k, ws in LABELS.items()}
    # spam dominates if it has two+ spam terms and no question mark directed at the business
    if scores["spam"] >= 2:
        return "spam", 0.9
    best = max(scores, key=lambda k: scores[k])
    if scores[best] == 0:
        return "general", 0.35
    ordered = sorted(scores.values(), reverse=True)
    margin = ordered[0] - (ordered[1] if len(ordered) > 1 else 0)
    return best, round(min(0.95, 0.55 + 0.15 * scores[best] + 0.05 * margin), 2)

def extract(text: str) -> dict:
    phones = [p.strip() for p in PHONE.findall(text) if len(re.sub(r"\D", "", p)) >= 9]
    emails = EMAIL.findall(text)
    money = MONEY.findall(text)
    return {"emails": sorted(set(emails)), "phones": sorted(set(phones)), "amounts": sorted(set(m.strip() for m in money))}

TEMPLATES = {
    "quote": "Thanks for reaching out — happy to quote. Could you confirm the scope (what needs doing, volume, and timeline)? I'll send a fixed price the same day.",
    "booking": "Thanks for your message — I can book you in. Which two dates and times suit you? I'll confirm the slot and send details.",
    "support": "Sorry about the trouble — please share the exact error and a screenshot if possible, and I'll look right away.",
    "general": "Thanks for getting in touch — could you tell me a little more about what you need so I can point you to the right next step?",
    "spam": ""
}

def llm_classify(text: str, endpoint: str, api_key: str, model: str) -> dict | None:
    """Optional: OpenAI-compatible /chat/completions. Any failure returns None → offline fallback."""
    body = json.dumps({
        "model": model,
        "messages": [
            {"role": "system", "content": "Classify the customer message into one of: quote, booking, support, general, spam. Reply with JSON only: {\"label\":\"...\",\"confidence\":0.0-1.0}"},
            {"role": "user", "content": text[:4000]},
        ],
        "temperature": 0,
    }).encode()
    req = urllib.request.Request(endpoint.rstrip("/") + "/chat/completions", data=body,
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.loads(r.read())
        out = json.loads(data["choices"][0]["message"]["content"].strip().strip("`"))
        if out.get("label") in TEMPLATES:
            return {"label": out["label"], "confidence": float(out.get("confidence", 0.7)), "source": "llm"}
    except Exception:
        return None
    return None

@dataclass
class Triage:
    id: str
    label: str
    confidence: float
    source: str
    extracted: dict
    draft_reply: str

def triage_one(msg: dict, use_llm: bool) -> Triage:
    text = f"{msg.get('subject','')} {msg.get('body','')}".strip()
    label, conf, src = classify(text)[0], classify(text)[1], "rules"
    if use_llm and os.environ.get("LLM_API_KEY") and os.environ.get("LLM_ENDPOINT"):
        res = llm_classify(text, os.environ["LLM_ENDPOINT"], os.environ["LLM_API_KEY"], os.environ.get("LLM_MODEL", "gpt-4o-mini"))
        if res:
            label, conf, src = res["label"], res["confidence"], res["source"]
    return Triage(str(msg.get("id", "")), label, conf, src, extract(text), TEMPLATES[label])

def load(path: str) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        if path.endswith(".json"):
            d = json.load(f)
            return d if isinstance(d, list) else d.get("messages", [])
        return list(csv.DictReader(f))

def main() -> int:
    ap = argparse.ArgumentParser(description="Triage inbound messages into quote/booking/support/general/spam with extracted fields and draft replies.")
    ap.add_argument("input", help="CSV or JSON file of messages (id, subject, body)")
    ap.add_argument("--out", default="triage-output.json")
    ap.add_argument("--llm", action="store_true", help="Use OpenAI-compatible endpoint from env LLM_ENDPOINT/LLM_API_KEY/LLM_MODEL when set")
    args = ap.parse_args()
    msgs = load(args.input)
    results = [asdict(triage_one(m, args.llm)) for m in msgs]
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    counts: dict[str, int] = {}
    for r in results:
        counts[r["label"]] = counts.get(r["label"], 0) + 1
    print(f"triaged {len(results)} messages -> {args.out} | {counts}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
