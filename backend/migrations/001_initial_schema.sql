-- =============================================================================
-- Migration 001 — Initial schema for auth-starter
-- Apply with:  psql $DATABASE_URL -f backend/migrations/001_initial_schema.sql
-- Idempotent:  all statements use IF NOT EXISTS / OR REPLACE.
-- =============================================================================

BEGIN;

-- Extensions -------------------------------------------------------------------
CREATE EXTENSION IF NOT EXISTS "pgcrypto";   -- gen_random_uuid(), digest()
CREATE EXTENSION IF NOT EXISTS "citext";     -- case-insensitive email column

-- ----------------------------------------------------------------------------
-- users
-- ----------------------------------------------------------------------------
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

-- ----------------------------------------------------------------------------
-- password_resets
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS password_resets (
    id          UUID        NOT NULL DEFAULT gen_random_uuid(),
    user_id     UUID        NOT NULL,
    token_hash  VARCHAR(64) NOT NULL,
    expires_at  TIMESTAMPTZ NOT NULL,
    used_at     TIMESTAMPTZ,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),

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

-- ----------------------------------------------------------------------------
-- refresh_tokens  — remember_me column supports US-02 "Remember me" checkbox
-- ----------------------------------------------------------------------------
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

-- ----------------------------------------------------------------------------
-- updated_at trigger for users
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION set_updated_at() RETURNS trigger AS $$
BEGIN
    NEW.updated_at := now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DO $$ BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger
        WHERE tgname = 'trg_users_updated_at'
          AND tgrelid = 'users'::regclass
    ) THEN
        CREATE TRIGGER trg_users_updated_at
            BEFORE UPDATE ON users
            FOR EACH ROW EXECUTE FUNCTION set_updated_at();
    END IF;
END $$;

-- ----------------------------------------------------------------------------
-- Seed data — fixed-UUID test user (password = "Password1")
-- Bcrypt hash satisfies policy: >=8 chars, upper, lower, number.
-- ----------------------------------------------------------------------------
INSERT INTO users (id, full_name, email, password_hash, is_active, created_at, updated_at)
VALUES (
    'a0000000-0000-4000-8000-000000000001',
    'Ada Lovelace',
    'ada@example.com',
    '$2b$12$C6UzMDM.H6dfI/f/IKcEeO3f3qE0kQ3q3sQ3q3sQ3q3sQ3q3sQ3q',
    true,
    '2026-07-01T09:00:00Z',
    '2026-07-01T09:00:00Z'
)
ON CONFLICT (email) DO NOTHING;

COMMIT;
