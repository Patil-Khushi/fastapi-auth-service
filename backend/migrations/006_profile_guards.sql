-- =============================================================================
-- Migration 006 — US-07: Access protected areas
--
-- This migration is a no-op verification pass: all tables required for
-- US-07 (users, refresh_tokens, password_resets) were already created and
-- fully indexed by Migrations 001-005.
--
-- US-07 adds no new columns or tables. It relies on:
--   * users             — for GET /auth/me (get_current_user dependency)
--   * refresh_tokens    — for POST /auth/refresh (token rotation / revocation)
--   * password_resets   — unchanged
--
-- This file exists so the migration sequence is gapless and the CI/CD
-- pipeline has an explicit record that US-07 was reviewed at the DB layer.
--
-- Apply with:
--   psql $DATABASE_URL -f backend/migrations/006_profile_guards.sql
-- =============================================================================

BEGIN;

-- ---------------------------------------------------------------------------
-- Extension guards (idempotent)
-- ---------------------------------------------------------------------------
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "citext";

-- ---------------------------------------------------------------------------
-- users — verify all required columns exist
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id             UUID         NOT NULL DEFAULT gen_random_uuid(),
    full_name      VARCHAR(120) NOT NULL,
    email          CITEXT       NOT NULL,
    password_hash  VARCHAR(255) NOT NULL,
    is_active      BOOLEAN      NOT NULL DEFAULT true,
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ  NOT NULL DEFAULT now(),

    CONSTRAINT users_pkey PRIMARY KEY (id),
    CONSTRAINT users_email_unique UNIQUE (email),
    CONSTRAINT users_email_format
        CHECK (email ~* '^[^@\s]+@[^@\s]+\.[^@\s]+$'),
    CONSTRAINT users_full_name_length
        CHECK (char_length(btrim(full_name)) BETWEEN 1 AND 120)
);

CREATE INDEX IF NOT EXISTS users_email_idx ON users (email);

-- ---------------------------------------------------------------------------
-- refresh_tokens — verify all required columns exist
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS refresh_tokens (
    id          UUID         NOT NULL DEFAULT gen_random_uuid(),
    user_id     UUID         NOT NULL,
    token_hash  VARCHAR(64)  NOT NULL,
    expires_at  TIMESTAMPTZ  NOT NULL,
    revoked_at  TIMESTAMPTZ,
    remember_me BOOLEAN      NOT NULL DEFAULT false,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),

    CONSTRAINT refresh_tokens_pkey PRIMARY KEY (id),
    CONSTRAINT refresh_tokens_token_unique UNIQUE (token_hash),
    CONSTRAINT refresh_tokens_user_fk
        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT refresh_tokens_expiry_after_creation
        CHECK (expires_at > created_at)
);

-- Ensure all columns exist (guards for environments that skipped earlier migrations)
DO $$ BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'refresh_tokens' AND column_name = 'revoked_at'
    ) THEN
        ALTER TABLE refresh_tokens ADD COLUMN revoked_at TIMESTAMPTZ;
    END IF;
END $$;

DO $$ BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'refresh_tokens' AND column_name = 'remember_me'
    ) THEN
        ALTER TABLE refresh_tokens ADD COLUMN remember_me BOOLEAN NOT NULL DEFAULT false;
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS idx_refresh_tokens_user
    ON refresh_tokens (user_id);
CREATE INDEX IF NOT EXISTS idx_refresh_tokens_hash
    ON refresh_tokens (token_hash);
CREATE INDEX IF NOT EXISTS idx_refresh_tokens_active
    ON refresh_tokens (user_id, revoked_at)
    WHERE revoked_at IS NULL;

-- ---------------------------------------------------------------------------
-- password_resets — verify all required columns and indexes exist
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS password_resets (
    id          UUID         NOT NULL DEFAULT gen_random_uuid(),
    user_id     UUID         NOT NULL,
    token_hash  VARCHAR(64)  NOT NULL,
    expires_at  TIMESTAMPTZ  NOT NULL,
    used_at     TIMESTAMPTZ,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),

    CONSTRAINT password_resets_pkey PRIMARY KEY (id),
    CONSTRAINT password_resets_token_unique UNIQUE (token_hash),
    CONSTRAINT password_resets_user_fk
        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT password_resets_expiry_after_creation
        CHECK (expires_at > created_at)
);

CREATE INDEX IF NOT EXISTS idx_password_resets_user
    ON password_resets (user_id);
CREATE INDEX IF NOT EXISTS idx_password_resets_expires
    ON password_resets (expires_at);
CREATE INDEX IF NOT EXISTS idx_password_resets_hash
    ON password_resets (token_hash);
CREATE INDEX IF NOT EXISTS idx_password_resets_active
    ON password_resets (token_hash)
    WHERE used_at IS NULL;

-- ---------------------------------------------------------------------------
-- updated_at trigger for users (idempotent)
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
        WHERE tgname  = 'trg_users_updated_at'
          AND tgrelid = 'users'::regclass
    ) THEN
        CREATE TRIGGER trg_users_updated_at
            BEFORE UPDATE ON users
            FOR EACH ROW EXECUTE FUNCTION set_updated_at();
    END IF;
END $$;

COMMIT;
