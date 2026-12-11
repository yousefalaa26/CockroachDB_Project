-- Seed data for the Simple Banking Transfer System (CockroachDB v23.1)
-- Run AFTER db/schema.sql.  Balances satisfy:
--   balance = opening_balance - SUM(sent, completed) + SUM(received, completed)
-- The verification queries at the bottom return zero rows when everything is consistent.

SET database = banking;

INSERT INTO users (user_id, full_name, email, phone, status) VALUES
  ('00000000-0000-4000-8000-000000000001', 'Ahmed Hassan', 'ahmed.hassan@example.com', '+201001112233', 'active'),
  ('00000000-0000-4000-8000-000000000002', 'Mona Ibrahim', 'mona.ibrahim@example.com', '+201002223344', 'active'),
  ('00000000-0000-4000-8000-000000000003', 'Omar Khaled', 'omar.khaled@example.com', '+201003334455', 'active'),
  ('00000000-0000-4000-8000-000000000004', 'Sara Mahmoud', 'sara.mahmoud@example.com', '+201004445566', 'active'),
  ('00000000-0000-4000-8000-000000000005', 'Youssef Adel', 'youssef.adel@example.com', NULL, 'active');

INSERT INTO accounts (account_id, user_id, account_number, currency, opening_balance, balance, status) VALUES
  ('10000000-0000-4000-8000-000000000001', '00000000-0000-4000-8000-000000000001', 'EG1000000001', 'EGP', 10000.0000, 12500.0000, 'active'),
  ('10000000-0000-4000-8000-000000000002', '00000000-0000-4000-8000-000000000001', 'EG1000000002', 'EGP', 2500.0000, 3500.0000, 'active'),
  ('10000000-0000-4000-8000-000000000003', '00000000-0000-4000-8000-000000000002', 'EG1000000003', 'EGP', 7500.0000, 10749.5000, 'active'),
  ('10000000-0000-4000-8000-000000000004', '00000000-0000-4000-8000-000000000003', 'EG1000000004', 'EGP', 1200.0000, 1400.5000, 'active'),
  ('10000000-0000-4000-8000-000000000005', '00000000-0000-4000-8000-000000000003', 'US1000000005', 'USD', 500.0000, 424.7500, 'active'),
  ('10000000-0000-4000-8000-000000000006', '00000000-0000-4000-8000-000000000004', 'EG1000000006', 'EGP', 30000.0000, 23000.0000, 'active'),
  ('10000000-0000-4000-8000-000000000007', '00000000-0000-4000-8000-000000000005', 'EG1000000007', 'EGP', 800.0000, 850.0000, 'active'),
  ('10000000-0000-4000-8000-000000000008', '00000000-0000-4000-8000-000000000002', 'US1000000008', 'USD', 100.0000, 175.2500, 'active');

INSERT INTO transactions (transaction_id, from_account_id, to_account_id, amount, currency, status, description, created_at) VALUES
  ('20000000-0000-4000-8000-000000000001', '10000000-0000-4000-8000-000000000001', '10000000-0000-4000-8000-000000000003', 1500.0000, 'EGP', 'completed', 'Rent share', '2026-12-01 11:00:00+02'),
  ('20000000-0000-4000-8000-000000000002', '10000000-0000-4000-8000-000000000003', '10000000-0000-4000-8000-000000000004', 250.5000, 'EGP', 'completed', 'Dinner split', '2026-12-02 12:00:00+02'),
  ('20000000-0000-4000-8000-000000000003', '10000000-0000-4000-8000-000000000006', '10000000-0000-4000-8000-000000000001', 5000.0000, 'EGP', 'completed', 'Freelance payment', '2026-12-03 13:00:00+02'),
  ('20000000-0000-4000-8000-000000000004', '10000000-0000-4000-8000-000000000004', '10000000-0000-4000-8000-000000000007', 100.0000, 'EGP', 'completed', 'Books', '2026-12-04 14:00:00+02'),
  ('20000000-0000-4000-8000-000000000005', '10000000-0000-4000-8000-000000000001', '10000000-0000-4000-8000-000000000002', 1000.0000, 'EGP', 'completed', 'Move to savings', '2026-12-05 15:00:00+02'),
  ('20000000-0000-4000-8000-000000000006', '10000000-0000-4000-8000-000000000005', '10000000-0000-4000-8000-000000000008', 75.2500, 'USD', 'completed', 'USD gift', '2026-12-06 16:00:00+02'),
  ('20000000-0000-4000-8000-000000000007', '10000000-0000-4000-8000-000000000006', '10000000-0000-4000-8000-000000000003', 2000.0000, 'EGP', 'completed', 'Loan repayment', '2026-12-07 17:00:00+02'),
  ('20000000-0000-4000-8000-000000000008', '10000000-0000-4000-8000-000000000007', '10000000-0000-4000-8000-000000000004', 50.0000, 'EGP', 'completed', 'Coffee', '2026-12-07 18:00:00+02');

-- One idempotency record per seeded transfer (the client-supplied key is a UUID string).
INSERT INTO idempotency_keys (idempotency_id, user_id, idempotency_key, request_hash, status, transaction_id, response_code, response_body, created_at) VALUES
  ('30000000-0000-4000-8000-000000000001', '00000000-0000-4000-8000-000000000001', 'seed-key-0001', 'seed-hash-0001', 'completed', '20000000-0000-4000-8000-000000000001', 200, '{"transaction_id": "20000000-0000-4000-8000-000000000001", "status": "completed"}', '2026-12-01 11:00:00+02'),
  ('30000000-0000-4000-8000-000000000002', '00000000-0000-4000-8000-000000000002', 'seed-key-0002', 'seed-hash-0002', 'completed', '20000000-0000-4000-8000-000000000002', 200, '{"transaction_id": "20000000-0000-4000-8000-000000000002", "status": "completed"}', '2026-12-02 12:00:00+02'),
  ('30000000-0000-4000-8000-000000000003', '00000000-0000-4000-8000-000000000004', 'seed-key-0003', 'seed-hash-0003', 'completed', '20000000-0000-4000-8000-000000000003', 200, '{"transaction_id": "20000000-0000-4000-8000-000000000003", "status": "completed"}', '2026-12-03 13:00:00+02'),
  ('30000000-0000-4000-8000-000000000004', '00000000-0000-4000-8000-000000000003', 'seed-key-0004', 'seed-hash-0004', 'completed', '20000000-0000-4000-8000-000000000004', 200, '{"transaction_id": "20000000-0000-4000-8000-000000000004", "status": "completed"}', '2026-12-04 14:00:00+02'),
  ('30000000-0000-4000-8000-000000000005', '00000000-0000-4000-8000-000000000001', 'seed-key-0005', 'seed-hash-0005', 'completed', '20000000-0000-4000-8000-000000000005', 200, '{"transaction_id": "20000000-0000-4000-8000-000000000005", "status": "completed"}', '2026-12-05 15:00:00+02'),
  ('30000000-0000-4000-8000-000000000006', '00000000-0000-4000-8000-000000000003', 'seed-key-0006', 'seed-hash-0006', 'completed', '20000000-0000-4000-8000-000000000006', 200, '{"transaction_id": "20000000-0000-4000-8000-000000000006", "status": "completed"}', '2026-12-06 16:00:00+02'),
  ('30000000-0000-4000-8000-000000000007', '00000000-0000-4000-8000-000000000004', 'seed-key-0007', 'seed-hash-0007', 'completed', '20000000-0000-4000-8000-000000000007', 200, '{"transaction_id": "20000000-0000-4000-8000-000000000007", "status": "completed"}', '2026-12-07 17:00:00+02'),
  ('30000000-0000-4000-8000-000000000008', '00000000-0000-4000-8000-000000000005', 'seed-key-0008', 'seed-hash-0008', 'completed', '20000000-0000-4000-8000-000000000008', 200, '{"transaction_id": "20000000-0000-4000-8000-000000000008", "status": "completed"}', '2026-12-07 18:00:00+02');

-- ---------------- verification queries (expected: 0 rows each) ----------------
-- 1) accounts whose balance does not match their transaction history
SELECT a.account_id, a.balance,
       a.opening_balance
         - COALESCE((SELECT sum(amount) FROM transactions t WHERE t.from_account_id = a.account_id AND t.status = 'completed'), 0)
         + COALESCE((SELECT sum(amount) FROM transactions t WHERE t.to_account_id   = a.account_id AND t.status = 'completed'), 0) AS expected_balance
FROM accounts a
WHERE a.balance <> a.opening_balance
         - COALESCE((SELECT sum(amount) FROM transactions t WHERE t.from_account_id = a.account_id AND t.status = 'completed'), 0)
         + COALESCE((SELECT sum(amount) FROM transactions t WHERE t.to_account_id   = a.account_id AND t.status = 'completed'), 0);

-- 2) transfers between accounts with different currencies (application rule)
SELECT t.transaction_id FROM transactions t
JOIN accounts f ON f.account_id = t.from_account_id
JOIN accounts r ON r.account_id = t.to_account_id
WHERE f.currency <> t.currency OR r.currency <> t.currency;
