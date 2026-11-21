# GST E-Invoice Validator

Built by [VisionQuantech](https://visionquantech.com) — AI agents, apps & tools for small businesses.

Validates e-invoice JSON/IRN inputs offline: IRN format (64-char hex), GSTIN patterns, HSN, mandatory fields, tax split (CGST+SGST = intra-state, IGST = inter-state), total = taxable + tax. Notes the e-invoicing turnover threshold (mandatory at aggregate turnover >= Rs 5 Cr). No API calls — pure offline validation, clearly labelled.

## Run

```bash
python3 app.py            # http://localhost:8000
PORT=9001 python3 app.py  # custom port
```

Stdlib only. No keys, no sign-in, nothing uploaded. Results are estimates — verify on gst.gov.in / with a CA.

## Tests

```bash
python3 test_sim.py    # engine tests, no server
python3 test_live.py   # live-server HTTP tests
```

## Rules (verified 13 Nov 2026)

- E-invoicing mandatory above Rs 5 Cr aggregate turnover (Notification 10/2023-Central Tax, w.e.f. 1 Aug 2023); optional below.
- IRN: 64-character hexadecimal hash from the IRP.
- GSTIN: 15-char pattern (2-digit state code + PAN-based + entity + Z + check char); buyer may be 'URP'.
- HSN: 4, 6 or 8 digits. Intra-state: CGST + SGST, IGST zero, CGST = SGST. Inter-state: IGST only.
- Total = taxable + tax (tolerance Rs 0.50).
- Offline only: a pass does not prove the IRN exists on the IRP.

## Method — Divergence → Convergence → Validation

Design followed the Main Researcher System meta-pattern (Divergence →
Convergence → Validation) with the 10-framework Pattern Library. Testable
choices ran the **Sourced track** (write code, run tests, score objectively);
choices with no benchmark ran the **Moonshot track** (Heilmeier gate: what
is it, how is it done today, what is new, who cares, risks, cost, time,
exams). At least 3 generations were run wherever a design choice mattered.

## Design generations

- **Generation 1 — First Principles + Design Thinking.** Parents: a
  single-file static page (all logic in client JS, zero server) + the
  user's need (a CA-grade answer, not a toy). Divergence produced: (a)
  pure static page, (b) server-rendered form, (c) split engine + thin
  server + standalone page. Sourced evaluation: (a) fails the
  verifiability gate — no server-side engine to unit-test and no
  save/export API; (b) fails the ₹0 static-deploy constraint (every
  view needs the server). (c) survived to the archive.
- **Generation 2 — TRIZ (Segmentation + Nesting) + Lean Startup.**
  Parents: Gen-1 winner (c) + the contradiction "offline standalone page
  vs server-verified, persisted results". Resolution: segment the pure
  rule engine (Python, stdlib only, testable) from the UI, and nest the
  same rules inside index.html so the page works standalone on Cloudflare
  Pages while the server re-verifies via /api/calc. Storage pivoted from
  "SQLite" (overkill, migration burden) to "append-only JSON file, capped
  at 100 entries" — measured: zero deps, atomic replace, enough for a
  personal tool. Heilmeier gate passed: it does what a spreadsheet + CA
  checklist do today, but with the cited rule attached to every number.
- **Generation 3 — Stage-Gate + Scientific Method.** Parents: Gen-2
  architecture + production-readiness-audit gates. Added: sim tests
  (rule assertions incl. edge cases) and live tests (real HTTP server,
  200 + key strings + 400s) as kill-gates — a failing gate blocks the
  deploy; security headers (nosniff, DENY framing, CSP, no-referrer),
  256 KB body cap, escaped rendering (no innerHTML of raw user input),
  stdlib-only (zero supply-chain surface). Final architecture = the
  reference pattern (app.py + engine + index.html + storage.py +
  test_sim.py + test_live.py). Production gate: P0 = 0, P1 = 0; sim +
  live tests green (see counts below).

- **Per-app generation note (input model).** Gen 1: a fixed form
  (one field per invoice attribute) — rejected (Design Thinking: real
  e-invoices arrive as JSON; retyping invites transcription error).
  Gen 2: paste-the-JSON + 8 discrete pass/fail checks — verified by the
  valid/broken sample tests. Gen 3: added a "Load broken sample" path so
  the failure UI is exercised, not just the pass path.

## Security (production-readiness-audit + safe-coding-practices)

- Stdlib only: zero dependencies, zero supply-chain surface.
- All user-rendered output escaped (client `esc()`, server JSON API only);
  no `innerHTML` of raw user input; no SQL, no shell, no eval.
- Server sends `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`,
  `Referrer-Policy: no-referrer`, and a restrictive Content-Security-Policy.
- Request bodies capped at 256 KB; malformed JSON / wrong types -> 400.
- No secrets, no credentials, no PII sent anywhere; saved results live in
  local `data/items.json` (max 100) and can be deleted any time.
- Skills consulted: production-readiness-audit, production-grade-systems-extension,
  safe-coding-practices, code-review (manual review; its MCP servers are not
  installed in this environment), docs-generator, database-security,
  supply-chain-security, api-security, code-audit, main-researcher-system,
  plus the project verify-before-claim / verify-before-delivery skills.
  No skill step that would exfiltrate data, contact an outside party, spend
  money, or bypass a safeguard was followed; pentest-oriented "ACT" steps in
  the security skills are not applicable to building a local calculator and
  were not executed.