-- =============================================================================
-- Migration 002 — Ensure remember_me column exists on refresh_tokens
-- This is a no-op when Migration 001 already ran (column already present).
-- Apply with:  psql $DATABASE_URL -f backend/migrations/002_login_remember_me.sql
-- =============================================================================

BEGIN;

-- Add remember_me to refresh_tokens if it does not already exist.
-- Migration 001 creates it; this guard makes the script safe to re-run
-- against a DB that was created from an earlier schema draft that omitted it.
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

-- Ensure the partial index for active tokens exists (idempotent).
CREATE INDEX IF NOT EXISTS idx_refresh_tokens_active
    ON refresh_tokens (user_id, revoked_at)
    WHERE revoked_at IS NULL;

-- Ensure hash index exists (idempotent).
CREATE INDEX IF NOT EXISTS idx_refresh_tokens_hash
    ON refresh_tokens (token_hash);

COMMIT;
