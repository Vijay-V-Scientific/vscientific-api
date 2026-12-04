"""V-Scientific API - application shell.

Assembles the endpoint routers (image, QR, data, text), the account/Stripe
routes and the billing middleware. Each concern lives in its own module; this
file only wires them together.

Run locally:  uvicorn main:app --reload --port 8000
Deploy:       Cloudflare Python Worker via src/worker.py.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from plans import _period  # re-exported for existing imports (tests)
from billing_engine import Billing
from endpoints_image import router as image_router
from endpoints_image_ops import router as image_ops_router
from endpoints_qr import router as qr_router
from endpoints_data import router as data_router
from endpoints_data_ops import router as data_ops_router
from endpoints_data_color import router as data_color_router
from endpoints_data_number import router as data_number_router
from endpoints_data_enc import router as data_enc_router
from endpoints_data_format import router as data_format_router
from endpoints_data_csv import router as data_csv_router
from endpoints_data_timestamp import router as data_timestamp_router
from endpoints_data_bool import router as data_bool_router
from endpoints_data_round import router as data_round_router
from endpoints_text import router as text_router
from endpoints_text_ops import router as text_ops_router
from endpoints_text_tools import router as text_tools_router
from endpoints_text_phonetic import router as text_phonetic_router
from endpoints_text_titlecase import router as text_titlecase_router
from endpoints_ids import router as ids_router
from endpoints_ids_nanoid import router as ids_nanoid_router
from billing_api import router as billing_router
from stripe_api import router as stripe_router

app = FastAPI(
    title="V-Scientific API",
    version="1.1.0",
    description=(
        "Stateless image, QR/barcode, text and data endpoints for developers. "
        "Free tier: 200 calls/month. Paid from 9 GBP/month for 25,000 calls."
    ),
)

# Endpoints
app.include_router(image_router)
app.include_router(image_ops_router)
app.include_router(qr_router)
app.include_router(data_router)
app.include_router(data_ops_router)
app.include_router(data_color_router)
app.include_router(data_number_router)
app.include_router(data_enc_router)
app.include_router(data_format_router)
app.include_router(data_csv_router)
app.include_router(data_timestamp_router)
app.include_router(data_bool_router)
app.include_router(data_round_router)
app.include_router(text_router)
app.include_router(text_ops_router)
app.include_router(text_tools_router)
app.include_router(text_phonetic_router)
app.include_router(text_titlecase_router)
app.include_router(ids_router)
app.include_router(ids_nanoid_router)
app.include_router(billing_router)
app.include_router(stripe_router)


# Public endpoints advertised at GET / (also drives the website docs).
ENDPOINTS = [
    "/image/info", "/image/exif-strip", "/image/resize",
    "/image/thumbnail", "/image/dominant-color",
    "/image/convert", "/image/crop", "/image/base64", "/image/compress",
    "/qr/generate", "/qr/svg",
    "/csv/to-json", "/data/hash", "/data/base64", "/data/base32",
    "/data/json", "/data/url", "/data/color", "/data/roman", "/data/number-words",
    "/data/mime", "/data/hex", "/data/bytes", "/data/duration", "/data/csv",
    "/data/timestamp", "/data/bool", "/data/round",
    "/text/stats", "/text/keywords", "/text/case", "/text/sentiment",
    "/text/regex", "/text/lorem", "/text/diff", "/text/transliterate", "/text/phonetic",
    "/text/titlecase",
    "/id/uuid", "/id/token", "/id/slug", "/id/password", "/id/nanoid",
]


@app.get("/")
async def health() -> dict:
    return {
        "name": "V-Scientific API",
        "version": "1.1.0",
        "status": "ok",
        "endpoints": ENDPOINTS,
    }


app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.add_middleware(Billing)
