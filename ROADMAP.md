# V-Scientific API — build roadmap

A stateless metered HTTP API on Cloudflare Workers (Python). Every endpoint is
one async `def` returning a dict (no threads — see the Cloudflare constraint),
lives in a single-concern `src/` module of ~100 lines, has its own test file,
and is advertised + billed before it ships.

## Architecture (what exists now)
- `src/main.py` — creates the app, `include_router` for every family router,
  the `ENDPOINTS` list (drives `/` docs + the website) and imports billing.
- `src/plans.py` — `_COST` (credits per endpoint) and `_KEYLESS` (demo endpoints).
- `src/billing_*.py` — D1-backed metering middleware; charges only on 2xx.
- `src/endpoints_*.py` — one module per concern (image, image_ops, qr, data,
  data_ops, data_color, data_number, data_enc, data_format, data_csv, text,
  text_ops, text_tools, ids). Each exports `router`.
- `tests/` — one `test_<module>.py` per `src` module, run against an in-memory
  D1 stand-in (no network). A sync-guard test fails if an advertised endpoint
  is not billed, or billed twice.

## Invariants (checked on every batch, before commit)
1. `.venv/bin/python -m pytest -q` is fully green.
2. Sync guard: `len(ENDPOINTS)` endpoints, all present in `_COST` or `_KEYLESS`,
   no duplicates.
3. No `src/endpoints_*.py` exceeds ~99 lines; every one has a `tests/test_*.py`.
4. README endpoint table, families and prose counts match reality.
5. Push to GitHub; **Actions CI must go green** (runs the suite) before tick.

## Endpoint families (built, in dependency order)
1. [x] **image** — info / exif-strip / resize / thumbnail / dominant-color
2. [x] **image_ops** — convert / crop / base64 (split from image, >99 lines)
3. [x] **image compress** (hero) — measured shrink, never larger than input
4. [x] **qr** — PNG + SVG
5. [x] **data** — csv→json / hash / base64 / base32
6. [x] **data_ops** — json / url
7. [x] **data_color** — hex→rgb/hsl/luminance
8. [x] **data_number** — roman / number-words
9. [x] **text** — stats / keywords / case / sentiment
10. [x] **text_ops** — regex / lorem
11. [x] **ids** — uuid / token / slug / password

## Free endpoint expansion (breadth; low risk, 1 credit each)
12. [x] Batch 7 — regex, lorem, json, url, password  (26 total, 130 tests)
13. [x] Batch 8 — color, roman, number-words, base32, diff, transliterate (32, 158)
14. [>] Batch 9 — mime, hex, bytes, duration, csv(→JSON pair), phonetic
15. [ ] More breadth as useful (see "candidate queue" at the bottom)

## Product (turn the API into the website + live service)
16. [ ] Website API-docs section generated from `ENDPOINTS` (single source of truth)
17. [ ] Pricing page wired to `plans.py` + Stripe checkout
18. [ ] Deploy to api.vijay.v.scientific.com; smoke-test against the live worker
19. [ ] Show Vijay the live review; open signups

## Deferred
- GPU hero (background removal) — needs a serverless-GPU account.
- `/image` OCR — needs an onnx model; heavier than the $5 Worker budget.

## Candidate queue (free, pure-stdlib, not yet built)
`/data/uuidv7`, `/text/titlecase` smart, `/data/math` (eval-safe), `/text/humanize`
(file size/relative-time already partly here), `/id/nanoid`, `/data/timestamp`
(unix↔ISO), `/text/case-convert` extras, `/data/bool` (parse "yes"/"1"/"on").
