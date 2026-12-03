-- V-Scientific API billing schema (Cloudflare D1)
-- Unified meter: every call costs "credits".
--   bundle = monthly credit allowance (plan_credits, resets each period)
--   credit_balance = permanent pay-as-you-go credits (never expire)
-- A call is served from the bundle first, then spills onto credit_balance.

CREATE TABLE IF NOT EXISTS keys (
  key            TEXT PRIMARY KEY,
  email          TEXT,
  plan           TEXT NOT NULL DEFAULT 'free',        -- free | starter | growth | scale
  plan_credits   INTEGER NOT NULL DEFAULT 200,        -- monthly allowance, in credits
  period         TEXT,                                -- 'YYYY-MM' current bundle month
  bundle_used    INTEGER NOT NULL DEFAULT 0,          -- credits spent from bundle this period
  credit_balance INTEGER NOT NULL DEFAULT 0,          -- pay-as-you-go credits
  stripe_customer TEXT,
  status         TEXT NOT NULL DEFAULT 'active',      -- active | blocked
  created_at     TEXT NOT NULL DEFAULT (datetime('now')),
  last_used_at   TEXT
);

CREATE INDEX IF NOT EXISTS idx_keys_email ON keys(email);

-- One row per served request (for usage reporting and debugging).
CREATE TABLE IF NOT EXISTS calls_log (
  id       INTEGER PRIMARY KEY AUTOINCREMENT,
  key      TEXT,
  endpoint TEXT,
  cost     INTEGER,
  source   TEXT,           -- 'bundle' | 'credits' | 'free'
  ts       TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_calls_key ON calls_log(key);
CREATE INDEX IF NOT EXISTS idx_calls_ts ON calls_log(ts);

-- Maps a Stripe Price id to what it grants, so plans/top-ups can be added
-- by editing this table (no redeploy needed).
CREATE TABLE IF NOT EXISTS products (
  price_id     TEXT PRIMARY KEY,
  kind         TEXT NOT NULL,          -- 'plan' | 'credits'
  plan         TEXT,                   -- when kind='plan': free|starter|growth|scale
  plan_credits INTEGER,                -- monthly allowance for that plan
  add_credits  INTEGER,                -- when kind='credits': permanent top-up
  label        TEXT,
  active       INTEGER NOT NULL DEFAULT 1
);
