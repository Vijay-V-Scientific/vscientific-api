# V-Scientific API

Small, fast, stateless HTTP utilities for developers and AI apps — images,
QR/barcodes, text and data — on a simple credit meter. No accounts to code
against, no SDK required, OpenAPI docs built in.

Built by [V-Scientific](https://vijay-v-scientific.com) — independent AI &
robotics research.

> The full public API is **free during beta** (200 credits/month). Pricing below
> is what it moves to; early users lock in the launch rates.

## Endpoints

| Family | Endpoint | What it does | Credits |
|--------|----------|--------------|:-------:|
| **Image** | `POST /image/info` | format, dimensions, aspect ratio, EXIF presence | 1 |
| | `POST /image/resize` | resize / keep-aspect | 3 |
| | `POST /image/thumbnail` | JPEG thumbnail | 3 |
| | `POST /image/dominant-color` | dominant-colour palette (median-cut) | 2 |
| | `POST /image/exif-strip` | remove EXIF/GPS metadata | 2 |
| | `POST /image/convert` | convert format (webp/jpeg/png/gif/bmp) | 2 |
| | `POST /image/crop` | crop by left/top/width/height | 2 |
| | `POST /image/base64` | image → base64 data URI | 1 |
| | `POST /image/compress` | re-encode to shrink (default WebP), never larger than input | 2 |
| **QR / barcode** | `POST /qr/generate` | QR PNG, custom size + colour | 2 |
| | `POST /qr/svg` | QR as scalable vector SVG | 2 |
| **Data** | `POST /csv/to-json` | CSV/TSV → JSON, auto-delimiter sniff | 1 |
| | `POST /data/hash` | md5/sha1/sha256/sha512 of text or file | 1 |
| | `POST /data/base64` | base64 encode / decode | 1 |
| | `POST /data/base32` | base32 encode / decode (casefold) | 1 |
| | `POST /data/json` | validate / pretty-print / minify JSON | 1 |
| | `POST /data/url` | URL encode / decode / query-string parse | 1 |
| | `POST /data/color` | hex → RGB / HSL / WCAG luminance | 1 |
| | `POST /data/roman` | integer → Roman numeral | 1 |
| | `POST /data/number-words` | integer → English words | 1 |
| | `POST /data/mime` | MIME type guess from filename/extension | 1 |
| | `POST /data/hex` | text → hex / hex → text | 1 |
| | `POST /data/bytes` | bytes ↔ human size (KiB/MiB…) | 1 |
| | `POST /data/duration` | seconds → days/hours/min/sec | 1 |
| | `POST /data/csv` | JSON records → CSV text | 1 |
| | `POST /data/timestamp` | unix epoch ↔ ISO-8601 (UTC) | 1 |
| | `POST /data/bool` | parse "yes"/"on"/"1"/"true" → boolean | 1 |
| | `POST /data/round` | round: decimals / significant / multiple | 1 |
| **Text** | `POST /text/stats` | words, chars, sentences, lines, reading time | 1 |
| | `POST /text/keywords` | top keywords, stop-word filtered | 1 |
| | `POST /text/case` | upper/snake/kebab/camel/title/sentence | 1 |
| | `POST /text/sentiment` | lexicon sentiment score + label | 1 |
| | `POST /text/regex` | regex match / search / findall / replace / split | 1 |
| | `POST /text/lorem` | placeholder words / sentences / paragraphs | 1 |
| | `POST /text/diff` | unified / context line diff, added/removed counts | 1 |
| | `POST /text/transliterate` | fold accents, ASCII transliteration | 1 |
| | `POST /text/phonetic` | spell text with the NATO phonetic alphabet | 1 |
| | `POST /text/titlecase` | smart title case (small words kept lower) | 1 |
| **Identifiers** | `GET /id/uuid` | N UUID v4s | 1 |
| | `GET /id/token` | N random tokens (urlsafe or hex) | 1 |
| | `POST /id/slug` | URL-safe slug | 1 |
| | `POST /id/password` | strong passwords, class guarantees | 1 |
| | `POST /id/nanoid` | NanoID (URL-safe, configurable alphabet) | 1 |

Forty-three endpoints, all metered the same way.

Interactive docs (Swagger) are served at `/docs` once running; OpenAPI at `/openapi.json`.

## Quick start

Get a free key, then call:

```bash
# 1. a key (email optional)
curl -X POST https://api.vijay-v-scientific.com/key \
  -H 'content-type: application/json' -d '{"email":"you@example.com"}'

# 2. use it
curl -X POST https://api.vijay-v-scientific.com/qr/generate \
  -H "x-api-key: vsc_XXXX" -d 'text=https://vijay-v-scientific.com' -o qr.png

# where's my balance?
curl https://api.vijay-v-scientific.com/usage -H "x-api-key: vsc_XXXX"
```

`/qr/generate`, `/text/stats`, `/id/uuid` and `/id/token` also work with **no
key** for quick demos (a key sent anyway is still charged).

## Pricing

| Plan | Credits / month | Price |
|------|----------------:|------|
| Free | 200 | free |
| Starter | 25,000 | 9 GBP / month |
| Growth | 100,000 | *(set in Stripe)* |
| Scale | 500,000 | *(set in Stripe)* |

Paid starts at **9 GBP / month for 25,000 calls**. Pay-as-you-go credit
top-ups are also available. One credit ≈ one lightweight call; heavier
operations cost more (table above).

## How it works

- **Cloudflare Workers (Python)** — runs at the edge, ~50 ms cold start,
  D1-backed metering. One `src/` module per concern (`endpoints_*`, `plans`,
  `billing_engine`, `stripe_api`), wired in `main.py`.
- **Metering** — a WSGI/ASGI billing middleware checks a key's balance on every
  request and commits the deduction only after a success (2xx). Failed calls
  are not charged.
- **Stripe** — webhook-verified fulfilment grants a plan or a credit top-up.

## Run locally

```bash
uv venv --python 3.12 .venv && uv pip install -r requirements.txt pytest httpx
.venv/bin/python -m uvicorn main:app --reload --port 8000   # from src/
.venv/bin/python -m pytest # 234 tests, no network
```

The tests run against an in-memory D1 stand-in (`tests/fake_d1.py`) and a real
Stripe signature roundtrip, so the suite proves the billing engine, the
endpoints and the entrypoint without a Cloudflare account.

## Deploy (Cloudflare)

```bash
wrangler d1 execute vijay-api-billing --command="$(cat schema.sql)" --remote  # create tables
wrangler secret put STRIPE_WEBHOOK_SECRET
wrangler deploy
```

## License

Source: MIT (see `LICENSE`). The hosted service at `api.vijay-v-scientific.com`
is provided as-is under its own terms.
