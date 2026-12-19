# AI Inbox Triage — classify customer messages, extract fields, draft replies

Python 3.10+, standard library only. Works offline. Optional OpenAI-compatible endpoint adds an LLM second opinion; if the call fails it silently falls back to the deterministic classifier.

## Run

```bash
python3 ai-inbox-triage/inbox_triage.py ai-inbox-triage/sample-messages.csv --out triage-output.json
# optional LLM pass (OpenAI-compatible; set env vars, no keys in code):
LLM_ENDPOINT=https://api.openai.com/v1 LLM_API_KEY=... LLM_MODEL=gpt-4o-mini \
  python3 ai-inbox-triage/inbox_triage.py messages.csv --llm --out triage-output.json
```

Input: CSV/JSON rows `{id, subject, body}`. Output per message: `label` (`quote|booking|support|general|spam`), `confidence`, `source` (`rules|llm`), extracted `emails / phones / amounts`, and a short `draft_reply` (spam gets an empty reply).

## Tests

```bash
python3 -m unittest discover -s ai-inbox-triage -v   # 8 tests, all passing
```

## Sample result

`sample-output.json` — the 5 sample messages classify as quote, booking, support, general, spam (one each).

## Limits (honest)

- Rules are keyword-based — the sample is small and tuned to service-business English. The optional LLM path is the accuracy upgrade; rules stay as fallback.
- Extraction covers emails, phone-like numbers and simple money strings; it does not do addresses or dates.
- No mailbox connection is included: output is JSON for whatever sends/reads it. Wiring to Gmail/IMAP or a form is a separate small job.
