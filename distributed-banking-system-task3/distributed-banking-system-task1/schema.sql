-- =====================================================================
-- Simple Banking Transfer System - Database Schema
-- Target: CockroachDB v23.1
-- Course: Distributed Database Systems (Alexandria University, Fall 2026)
--
-- Run with:  cockroach sql --insecure --host=<host>:26257 -f db/schema.sql
-- The script is safe to run more than once (IF NOT EXISTS everywhere).
-- Change the database name below if your infrastructure uses another one.
-- =====================================================================

CREATE DATABASE IF NOT EXISTS banking;
SET database = banking;

-- ---------------------------------------------------------------------
-- 1. users : the people who own accounts
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    user_id     UUID        NOT NULL DEFAULT gen_random_uuid(),
    full_name   STRING      NOT NULL,
    email       STRING      NOT NULL,
    phone       STRING      NULL,
    status      STRING      NOT NULL DEFAULT 'active',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT users_pkey         PRIMARY KEY (user_id),
    CONSTRAINT users_email_key    UNIQUE (email),
    CONSTRAINT users_phone_key    UNIQUE (phone),
    CONSTRAINT users_name_not_blank  CHECK (length(trim(full_name)) > 0),
    CONSTRAINT users_email_has_at    CHECK (email LIKE '%_@_%'),
    CONSTRAINT users_status_valid    CHECK (status IN ('active', 'suspended', 'closed'))
);

-- ---------------------------------------------------------------------
-- 2. accounts : money containers; each belongs to exactly one user
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS accounts (
    account_id      UUID          NOT NULL DEFAULT gen_random_uuid(),
    user_id         UUID          NOT NULL,
    account_number  STRING        NOT NULL,
    currency        STRING        NOT NULL DEFAULT 'EGP',
    opening_balance DECIMAL(19,4) NOT NULL DEFAULT 0,
    balance         DECIMAL(19,4) NOT NULL DEFAULT 0,
    status          STRING        NOT NULL DEFAULT 'active',
    created_at      TIMESTAMPTZ   NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ   NOT NULL DEFAULT now(),

    CONSTRAINT accounts_pkey               PRIMARY KEY (account_id),
    CONSTRAINT accounts_account_number_key UNIQUE (account_number),
    CONSTRAINT accounts_user_id_fkey       FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT accounts_balance_non_negative         CHECK (balance >= 0),
    CONSTRAINT accounts_opening_balance_non_negative CHECK (opening_balance >= 0),
    CONSTRAINT accounts_currency_format              CHECK (currency ~ '^[A-Z]{3}$'),
    CONSTRAINT accounts_status_valid                 CHECK (status IN ('active', 'frozen', 'closed')),

    INDEX accounts_user_id_idx (user_id)
);

-- ---------------------------------------------------------------------
-- 3. transactions : immutable record of every money transfer
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS transactions (
    transaction_id   UUID          NOT NULL DEFAULT gen_random_uuid(),
    from_account_id  UUID          NOT NULL,
    to_account_id    UUID          NOT NULL,
    amount           DECIMAL(19,4) NOT NULL,
    currency         STRING        NOT NULL DEFAULT 'EGP',
    status           STRING        NOT NULL DEFAULT 'completed',
    description      STRING        NULL,
    created_at       TIMESTAMPTZ   NOT NULL DEFAULT now(),

    CONSTRAINT transactions_pkey PRIMARY KEY (transaction_id),
    CONSTRAINT transactions_from_account_fkey FOREIGN KEY (from_account_id)
        REFERENCES accounts (account_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT transactions_to_account_fkey FOREIGN KEY (to_account_id)
        REFERENCES accounts (account_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT transactions_amount_positive   CHECK (amount > 0),
    CONSTRAINT transactions_different_accounts CHECK (from_account_id <> to_account_id),
    CONSTRAINT transactions_currency_format    CHECK (currency ~ '^[A-Z]{3}$'),
    CONSTRAINT transactions_status_valid       CHECK (status IN ('completed', 'failed', 'reversed')),

    INDEX transactions_from_account_idx (from_account_id, created_at DESC),
    INDEX transactions_to_account_idx   (to_account_id, created_at DESC)
);

-- ---------------------------------------------------------------------
-- 4. idempotency_keys : makes retried transfer requests safe
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS idempotency_keys (
    idempotency_id  UUID        NOT NULL DEFAULT gen_random_uuid(),
    user_id         UUID        NOT NULL,
    idempotency_key STRING      NOT NULL,
    request_hash    STRING      NOT NULL,
    status          STRING      NOT NULL DEFAULT 'in_progress',
    transaction_id  UUID        NULL,
    response_code   INT         NULL,
    response_body   JSONB       NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at      TIMESTAMPTZ NOT NULL DEFAULT (now() + INTERVAL '24 hours'),

    CONSTRAINT idempotency_keys_pkey PRIMARY KEY (idempotency_id),
    CONSTRAINT idempotency_keys_user_key_unique UNIQUE (user_id, idempotency_key),
    CONSTRAINT idempotency_keys_transaction_id_key UNIQUE (transaction_id),
    CONSTRAINT idempotency_keys_user_id_fkey FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT idempotency_keys_transaction_id_fkey FOREIGN KEY (transaction_id)
        REFERENCES transactions (transaction_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT idempotency_keys_key_not_blank CHECK (length(trim(idempotency_key)) > 0),
    CONSTRAINT idempotency_keys_status_valid  CHECK (status IN ('in_progress', 'completed', 'failed')),
    CONSTRAINT idempotency_keys_completed_has_transaction
        CHECK (status <> 'completed' OR transaction_id IS NOT NULL)
);
