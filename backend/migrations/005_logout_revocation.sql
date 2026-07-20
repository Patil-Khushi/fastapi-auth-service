-- =============================================================================
-- Migration 005 — Ensure refresh_tokens table fully supports logout revocation
--                 for US-06 (Log out).
--
-- This migration is idempotent: every statement uses IF NOT EXISTS / OR REPLACE.
-- It is safe to run against a database that already has these objects from
-- Migrations 001 or 002.
--
-- Changes verified / enforced:
--   1. refresh_tokens table exists with revoked_at column (logout flag)
--   2. Partial index on active tokens (WHERE revoked_at IS NULL)
--   3. Index on token_hash for fast cookie-to-row lookup during logout
--   4. Index on user_id for revoking all tokens of a user
--
-- Apply with:
--   psql $DATABASE_URL -f backend/migrations/005_logout_revocation.sql
-- =============================================================================

BEGIN;

-- ---------------------------------------------------------------------------
-- Extension guards (idempotent)
-- ---------------------------------------------------------------------------
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "citext";

-- ---------------------------------------------------------------------------
-- refresh_tokens — main table (idempotent via IF NOT EXISTS)
--
-- The revoked_at column is the key column for US-06: it is NULL while the
-- token is active and set to a TIMESTAMPTZ when the token is revoked on
-- logout (or during rotation).
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS refresh_tokens (
    id          UUID         NOT NULL DEFAULT gen_random_uuid(),
    user_id     UUID         NOT NULL,
    token_hash  VARCHAR(64)  NOT NULL,      -- SHA-256 hex; raw token never stored (NFR-04)
    expires_at  TIMESTAMPTZ  NOT NULL,
    revoked_at  TIMESTAMPTZ,               -- NULL = active; non-NULL = revoked (logout/rotation)
    remember_me BOOLEAN      NOT NULL DEFAULT false,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),

    CONSTRAINT refresh_tokens_pkey
        PRIMARY KEY (id),
    CONSTRAINT refresh_tokens_token_unique
        UNIQUE (token_hash),
    CONSTRAINT refresh_tokens_user_fk
        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT refresh_tokens_expiry_after_creation
        CHECK (expires_at > created_at)
);

-- ---------------------------------------------------------------------------
-- Ensure revoked_at column exists (guard for databases created before
-- Migration 001 added it).
-- ---------------------------------------------------------------------------
DO $$ BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_name  = 'refresh_tokens'
          AND column_name = 'revoked_at'
    ) THEN
        ALTER TABLE refresh_tokens
            ADD COLUMN revoked_at TIMESTAMPTZ;
    END IF;
END $$;

-- ---------------------------------------------------------------------------
-- Ensure remember_me column exists (guard from Migration 002).
-- ---------------------------------------------------------------------------
DO $$ BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_name  = 'refresh_tokens'
          AND column_name = 'remember_me'
    ) THEN
        ALTER TABLE refresh_tokens
            ADD COLUMN remember_me BOOLEAN NOT NULL DEFAULT false;
    END IF;
END $$;

-- ---------------------------------------------------------------------------
-- Indexes — all idempotent via IF NOT EXISTS
-- ---------------------------------------------------------------------------

-- Lookup active tokens for a user (used by revoke_all_for_user on password reset)
CREATE INDEX IF NOT EXISTS idx_refresh_tokens_user
    ON refresh_tokens (user_id);

-- Fast hash-to-row lookup (used by logout and refresh endpoints)
CREATE INDEX IF NOT EXISTS idx_refresh_tokens_hash
    ON refresh_tokens (token_hash);

-- Partial index: only active (non-revoked) tokens
-- Critical for logout: quickly locate the active token matching the cookie.
CREATE INDEX IF NOT EXISTS idx_refresh_tokens_active
    ON refresh_tokens (user_id, revoked_at)
    WHERE revoked_at IS NULL;

COMMIT;
