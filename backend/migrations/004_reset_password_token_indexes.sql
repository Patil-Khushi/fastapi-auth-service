-- =============================================================================
-- Migration 004 — Ensure all password_resets indexes are present for
--                 the reset-password feature (US-05).
--
-- This migration is idempotent: every statement uses IF NOT EXISTS.
-- It is safe to run against a database that already has these indexes
-- (created by Migration 001 or 003).
--
-- Apply with:
--   psql $DATABASE_URL -f backend/migrations/004_reset_password_token_indexes.sql
-- =============================================================================

BEGIN;

-- ---------------------------------------------------------------------------
-- Extension guards (idempotent)
-- ---------------------------------------------------------------------------
CREATE EXTENSION IF NOT EXISTS "pgcrypto";   -- gen_random_uuid(), digest()
CREATE EXTENSION IF NOT EXISTS "citext";     -- case-insensitive email

-- ---------------------------------------------------------------------------
-- Ensure the password_resets table exists with the correct schema.
-- IF NOT EXISTS makes this a no-op when Migration 001 / 003 already ran.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS password_resets (
    id          UUID         NOT NULL DEFAULT gen_random_uuid(),
    user_id     UUID         NOT NULL,
    token_hash  VARCHAR(64)  NOT NULL,
    expires_at  TIMESTAMPTZ  NOT NULL,
    used_at     TIMESTAMPTZ,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),

    CONSTRAINT password_resets_pkey
        PRIMARY KEY (id),

    CONSTRAINT password_resets_token_unique
        UNIQUE (token_hash),

    CONSTRAINT password_resets_user_fk
        FOREIGN KEY (user_id)
        REFERENCES users (id)
        ON DELETE CASCADE,

    CONSTRAINT password_resets_expiry_after_creation
        CHECK (expires_at > created_at)
);

-- ---------------------------------------------------------------------------
-- Indexes — all idempotent via IF NOT EXISTS
-- ---------------------------------------------------------------------------

-- Fast lookup by user (list all reset requests for a user)
CREATE INDEX IF NOT EXISTS idx_password_resets_user
    ON password_resets (user_id);

-- Cleanup job: find tokens past their expiry window
CREATE INDEX IF NOT EXISTS idx_password_resets_expires
    ON password_resets (expires_at);

-- Primary verification path: hash -> row (used by reset_password service)
CREATE INDEX IF NOT EXISTS idx_password_resets_hash
    ON password_resets (token_hash);

-- ---------------------------------------------------------------------------
-- Partial index: only unexpired, unused tokens
-- Speeds up the common case: "is this token still valid?"
-- ---------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_password_resets_active
    ON password_resets (token_hash)
    WHERE used_at IS NULL;

-- ---------------------------------------------------------------------------
-- Ensure refresh_tokens table and its indexes are present
-- (needed for the "revoke all on password reset" step in US-05)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS refresh_tokens (
    id          UUID        NOT NULL DEFAULT gen_random_uuid(),
    user_id     UUID        NOT NULL,
    token_hash  VARCHAR(64) NOT NULL,
    expires_at  TIMESTAMPTZ NOT NULL,
    revoked_at  TIMESTAMPTZ,
    remember_me BOOLEAN     NOT NULL DEFAULT false,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT refresh_tokens_pkey PRIMARY KEY (id),
    CONSTRAINT refresh_tokens_token_unique UNIQUE (token_hash),
    CONSTRAINT refresh_tokens_user_fk
        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT refresh_tokens_expiry_after_creation
        CHECK (expires_at > created_at)
);

CREATE INDEX IF NOT EXISTS idx_refresh_tokens_user
    ON refresh_tokens (user_id);

CREATE INDEX IF NOT EXISTS idx_refresh_tokens_hash
    ON refresh_tokens (token_hash);

CREATE INDEX IF NOT EXISTS idx_refresh_tokens_active
    ON refresh_tokens (user_id, revoked_at)
    WHERE revoked_at IS NULL;

COMMIT;
