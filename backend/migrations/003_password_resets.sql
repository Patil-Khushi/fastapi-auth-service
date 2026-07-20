-- =============================================================================
-- Migration 003 — Ensure password_resets table and indexes are fully in place
--
-- This migration is idempotent: every statement uses IF NOT EXISTS / OR REPLACE.
-- It is safe to run against a database that was created from Migration 001,
-- which already includes the password_resets table; the DO block guards will
-- skip any object that already exists.
--
-- Apply with:
--   psql $DATABASE_URL -f backend/migrations/003_password_resets.sql
-- =============================================================================

BEGIN;

-- ---------------------------------------------------------------------------
-- Extension guard (idempotent)
-- ---------------------------------------------------------------------------
CREATE EXTENSION IF NOT EXISTS "pgcrypto";   -- gen_random_uuid(), digest()
CREATE EXTENSION IF NOT EXISTS "citext";     -- case-insensitive email

-- ---------------------------------------------------------------------------
-- password_resets table  (FR-04 forgot password, FR-05 reset password)
--
-- Single-use tokens emailed to the user.  Only token_hash is stored (NFR-04).
-- BR-10: token valid for RESET_TOKEN_TTL_MINUTES minutes (default 30).
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS password_resets (
    id          UUID         NOT NULL DEFAULT gen_random_uuid(),
    user_id     UUID         NOT NULL,
    token_hash  VARCHAR(64)  NOT NULL,      -- SHA-256 hex of the emailed raw token
    expires_at  TIMESTAMPTZ  NOT NULL,      -- BR-10: now() + 30 min at issue time
    used_at     TIMESTAMPTZ,               -- NULL until consumed; non-NULL = used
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
-- Indexes
-- ---------------------------------------------------------------------------

-- Lookup by user (e.g. "list all reset requests for this user")
CREATE INDEX IF NOT EXISTS idx_password_resets_user
    ON password_resets (user_id);

-- Cleanup job: find tokens past their expiry
CREATE INDEX IF NOT EXISTS idx_password_resets_expires
    ON password_resets (expires_at);

-- Fast token verification: hash -> row
CREATE INDEX IF NOT EXISTS idx_password_resets_hash
    ON password_resets (token_hash);

-- ---------------------------------------------------------------------------
-- set_updated_at() function and trigger for users (idempotent)
-- Included here so this migration can be applied to a fresh DB that skipped
-- Migration 001 (e.g. a dedicated test environment).
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION set_updated_at() RETURNS trigger AS $$
BEGIN
    NEW.updated_at := now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DO $$ BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger
        WHERE tgname   = 'trg_users_updated_at'
          AND tgrelid  = 'users'::regclass
    ) THEN
        CREATE TRIGGER trg_users_updated_at
            BEFORE UPDATE ON users
            FOR EACH ROW EXECUTE FUNCTION set_updated_at();
    END IF;
END $$;

COMMIT;
