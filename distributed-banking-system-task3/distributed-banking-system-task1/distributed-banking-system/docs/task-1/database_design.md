# Database Design – Simple Banking Transfer System

Course: Distributed Database Systems (Alexandria University, Fall 2026)
Database: CockroachDB v23.1 · Files: `db/schema.sql`, `db/seed.sql`, `docs/task-1/erd.mmd`, `docs/task-1/erd.png`

> **Verification status.** The SQL was executed successfully on PostgreSQL 16 (with `STRING`→`TEXT` and inline indexes converted to `CREATE INDEX`). It has **not** been executed on CockroachDB v23.1. Run it on the cluster before relying on it (see section 15).

## 1. Database overview

The system lets users hold accounts and transfer money between accounts. Four tables are used:

| Table | Purpose |
|---|---|
| `users` | People who own accounts |
| `accounts` | Money containers with a balance |
| `transactions` | Permanent record of each transfer |
| `idempotency_keys` | Remembers each request so a retry never moves money twice |

The database is named `banking` in the scripts. Change the first lines of `schema.sql`/`seed.sql` if your Docker setup uses another name.

## 2–3. Tables and columns

### users
| Column | Type | Meaning |
|---|---|---|
| `user_id` | UUID, PK, default `gen_random_uuid()` | Unique id of the user |
| `full_name` | STRING, NOT NULL | Display name (must not be blank) |
| `email` | STRING, NOT NULL, UNIQUE | Login/contact; must contain `@` |
| `phone` | STRING, UNIQUE, nullable | Optional phone number |
| `status` | STRING, default `active` | `active`, `suspended`, `closed` |
| `created_at`, `updated_at` | TIMESTAMPTZ, default `now()` | Audit timestamps |

### accounts
| Column | Type | Meaning |
|---|---|---|
| `account_id` | UUID, PK | Internal id |
| `user_id` | UUID, FK → `users`, NOT NULL | Owner |
| `account_number` | STRING, NOT NULL, UNIQUE | Human-facing number |
| `currency` | STRING, default `EGP` | 3 capital letters (e.g. `EGP`, `USD`) |
| `opening_balance` | DECIMAL(19,4), default 0 | Balance when the account was created; never changes |
| `balance` | DECIMAL(19,4), default 0, **CHECK ≥ 0** | Current balance |
| `status` | STRING, default `active` | `active`, `frozen`, `closed` |
| `created_at`, `updated_at` | TIMESTAMPTZ | Audit timestamps |

`DECIMAL` is used (not FLOAT) so money has no rounding errors. `opening_balance` exists so that `balance` can always be checked against the transaction history (section 8).

### transactions
| Column | Type | Meaning |
|---|---|---|
| `transaction_id` | UUID, PK | Unique id of the transfer |
| `from_account_id` | UUID, FK → `accounts`, NOT NULL | Sender |
| `to_account_id` | UUID, FK → `accounts`, NOT NULL | Receiver |
| `amount` | DECIMAL(19,4), NOT NULL, **CHECK > 0** | Amount moved |
| `currency` | STRING, default `EGP` | Currency of the transfer |
| `status` | STRING, default `completed` | `completed`, `failed`, `reversed` |
| `description` | STRING, nullable | Optional note |
| `created_at` | TIMESTAMPTZ | When it happened |

Rows are only ever inserted, never edited, so the table works as an audit log.

### idempotency_keys
| Column | Type | Meaning |
|---|---|---|
| `idempotency_id` | UUID, PK | Internal id |
| `user_id` | UUID, FK → `users`, NOT NULL | Who sent the request |
| `idempotency_key` | STRING, NOT NULL | Unique token chosen by the client for one logical transfer |
| `request_hash` | STRING, NOT NULL | Hash of the request body (to detect a key reused with different data) |
| `status` | STRING, default `in_progress` | `in_progress`, `completed`, `failed` |
| `transaction_id` | UUID, FK → `transactions`, UNIQUE, nullable | The transfer this key produced |
| `response_code`, `response_body` | INT, JSONB, nullable | Saved answer, replayed on retries |
| `created_at`, `expires_at` | TIMESTAMPTZ | `expires_at` defaults to now + 24 h |

## 4–5. Keys, relationships and cardinality

| Relationship | Cardinality | Foreign key |
|---|---|---|
| users → accounts | one-to-many (a user has 0..n accounts; an account has exactly 1 owner) | `accounts.user_id` |
| accounts → transactions (sent) | one-to-many | `transactions.from_account_id` |
| accounts → transactions (received) | one-to-many | `transactions.to_account_id` |
| users → idempotency_keys | one-to-many | `idempotency_keys.user_id` |
| transactions → idempotency_keys | one-to-zero-or-one | `idempotency_keys.transaction_id` (UNIQUE) |

All foreign keys use `ON DELETE RESTRICT`: a user, account or transaction cannot be deleted while other rows depend on it. This protects the financial history (use `status = 'closed'` instead of deleting).

## 6. Constraints and their purpose

| Constraint | Rule enforced |
|---|---|
| `accounts_balance_non_negative` | Balance can never go below 0 |
| `transactions_amount_positive` | Amount must be > 0 |
| `transactions_different_accounts` | Sender ≠ receiver |
| `from_account_id`/`to_account_id` NOT NULL + FKs | A transfer always has a real sender and receiver |
| `*_status_valid` | Status fields only hold known values |
| `*_currency_format` | Currency is a 3-letter uppercase code |
| `users_email_key`, `users_phone_key`, `accounts_account_number_key` | No duplicate emails, phones or account numbers |
| `idempotency_keys_user_key_unique (user_id, idempotency_key)` | **The core duplicate-prevention rule** |
| `idempotency_keys_transaction_id_key` | One transfer cannot be linked to two keys |
| `idempotency_keys_completed_has_transaction` | A key marked `completed` must point to a transaction |

Rules the database **cannot** express (they live in the application): both accounts must have the same currency, both must be `active`, and `transactions.currency` must match the accounts.

## 7. Indexes and their purpose

| Index | Columns | Purpose |
|---|---|---|
| primary keys / UNIQUE constraints | – | Automatically indexed; give fast lookups by id, email, account number, idempotency key |
| `accounts_user_id_idx` | `user_id` | List a user's accounts; also used by the FK |
| `transactions_from_account_idx` | `from_account_id, created_at DESC` | Account history of money sent, newest first; FK support |
| `transactions_to_account_idx` | `to_account_id, created_at DESC` | Account history of money received; FK support |

Deliberately **not** created: a standalone index on `created_at` (or `expires_at`). Timestamp-only indexes are sequential and send every new write to the same range. Each extra index also costs a write on every transfer.

## 8. Banking business rules

1. Balance ≥ 0 (CHECK).
2. Transfer has a sender and a receiver (NOT NULL + FK), and they differ (CHECK).
3. Amount > 0 (CHECK).
4. A retried request never repeats a transfer (idempotency key, section 13).
5. Balances and records stay consistent: both account updates and the transaction insert happen in one database transaction. For every account:
   `balance = opening_balance − Σ(completed sent) + Σ(completed received)`.
   The verification queries at the end of `seed.sql` check this and return 0 rows when it holds.

## 9. Distributed database design decisions

CockroachDB splits each table's data into **ranges** ordered by primary key, replicates each range with Raft, and spreads ranges across nodes. The design therefore avoids keys that make all new writes land in one place and keeps each transfer touching few rows.

## 10. UUID versus sequential IDs

- A sequential key (`SERIAL`, `INT` counter) means new rows are always inserted at the end of the key space, i.e. into **one range on one node**. That range becomes a write hotspot.
- `gen_random_uuid()` produces random values, so inserts are spread over the key space and can land on different ranges.
- Trade-off: UUIDs are larger (16 bytes), unreadable, and give no ordering. That is why `accounts` also has a readable `account_number`, and `transactions` is ordered by `created_at` through its index.

CockroachDB also offers `unique_rowid()` and hash-sharded indexes as other options; they were not needed here.

## 11. Potential hotspots and transaction contention

| Risk | Explanation | Mitigation in this design |
|---|---|---|
| Sequential insert hotspot | Sequential PKs or timestamp indexes write to one range | UUID primary keys; no timestamp-only indexes |
| **Hot account** | Many transfers to/from one account (e.g. a shop or a test account) all update the same row, so they conflict whatever the key type is | Cannot be fixed by schema alone. Retries handle it; tests should avoid funnelling load into one account |
| Idempotency key collisions | Two concurrent requests with the same key write the same row | Intended: one succeeds, the other waits or retries and then sees the stored result |
| Index write cost | Every transfer writes to 2 account rows, 1 transaction row + its 2 index entries, 1 idempotency row | Index count kept low |

**Not guaranteed.** The schema does *not* guarantee that load is balanced across nodes. CockroachDB's automatic range splitting and rebalancing help, but how evenly the three/four nodes are used depends on the workload, data volume, and cluster settings. This must be measured: run the load test, then check per-node SQL/KV request counts and range/leaseholder distribution in the DB Console, with a uniform account distribution and with a deliberately skewed one.

## 12. How concurrent transfers are handled

CockroachDB runs all transactions at **SERIALIZABLE** isolation, which behaves as if transactions ran one at a time. When two transactions conflict (for example, both change the same account), one of them is aborted with a **retry error (SQLSTATE `40001`)**. The application must catch this and re-run the *whole* transaction.

Design points that help:
- Each transfer reads and writes only 2 account rows, so conflicts are limited to transfers sharing an account.
- The recommended pattern is to lock the two accounts with `SELECT ... FOR UPDATE`, **always in ascending `account_id` order**. Consistent ordering reduces the chance of two transfers waiting on each other in a cycle (A→B and B→A at the same time).
- The balance check is in the same transaction as the update, and the `CHECK (balance >= 0)` constraint acts as a final safety net: even buggy application code cannot commit a negative balance.

## 13. How idempotency prevents duplicate transfers

Problem: a client sends a transfer, the network drops the reply, and the client retries. Without protection, money moves twice.

Solution: the client generates a unique `idempotency_key` for each logical transfer and sends the same key on every retry.

1. The server inserts a row in `idempotency_keys` as the **first step inside the transfer transaction**.
2. `UNIQUE (user_id, idempotency_key)` means a second insert with the same key fails. Then the server reads the existing row:
   - `completed` → return the saved `response_code`/`response_body` (no new transfer).
   - `request_hash` differs → reject, the key was reused for a different request.
3. Because the key row and the money movement commit **together or not at all**, there is no state where money moved but the key is missing (or the reverse).
4. If the transaction hits a `40001` error, it rolls back completely (including the key row) and the retry starts clean.

**Retries and idempotency are two different layers that work together:** the *transaction retry loop* handles database conflicts inside one request; the *idempotency key* handles the client re-sending the same request. Expired keys (`expires_at`) are cleaned up by a periodic batched `DELETE`; no index is kept for this.

## 14. Step-by-step: how a money transfer works

Request: user U sends `amount` from account A to account B with key K.

1. `BEGIN`.
2. Insert row into `idempotency_keys (user_id=U, key=K, request_hash, status='in_progress')`.
   If it already exists → return the saved result (or reject if the hash differs) and stop.
3. Read A and B with `SELECT ... FOR UPDATE`, ordered by `account_id`.
4. Application checks: A and B exist, both `active`, same currency, A is owned by U, `amount > 0`, `A.balance >= amount`. If not → `ROLLBACK` and return an error.
5. `UPDATE accounts SET balance = balance - amount, updated_at = now() WHERE account_id = A`.
6. `UPDATE accounts SET balance = balance + amount, updated_at = now() WHERE account_id = B`.
7. `INSERT INTO transactions (from_account_id=A, to_account_id=B, amount, currency, status='completed')`.
8. Update the idempotency row: `status='completed'`, `transaction_id=<new id>`, store the response.
9. `COMMIT`. If any step raises SQLSTATE `40001`, roll back and repeat from step 1 (with a small backoff and a retry limit).

## 15. Validation performed

| Check | Result |
|---|---|
| `schema.sql` executed on PostgreSQL 16 after syntax conversion | Passed |
| `seed.sql` executed after schema | Passed (5 users, 8 accounts, 8 transactions, 8 idempotency keys) |
| Balance-consistency query | 0 mismatching accounts |
| Currency-consistency query | 0 mismatches |
| Negative tests (negative balance, zero amount, self-transfer, NULL receiver, unknown FK, duplicate key, completed key without transaction, deleting a user with accounts) | All rejected as expected |
| One valid transfer + idempotency key in a single transaction | Committed; consistency query still 0 rows |
| ERD rendered with Mermaid CLI | `erd.png` produced and visually inspected |
| **Execution on CockroachDB v23.1** | **Not verified** |

To verify on CockroachDB: `cockroach sql --insecure --host=<haproxy>:26257 -f db/schema.sql`, then `-f db/seed.sql`, and confirm the last two queries return no rows.
