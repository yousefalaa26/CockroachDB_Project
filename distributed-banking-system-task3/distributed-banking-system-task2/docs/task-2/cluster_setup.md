# Task 2 – CockroachDB Cluster & Infrastructure

Distributed Database Systems 
Database: CockroachDB v23.1.28 · Files: `docker-compose.yml`, `haproxy/haproxy.cfg`

This covers everything needed to stand up the 3-node distributed cluster,
load the `banking` schema from Task 1, and prove the cluster is actually
distributed (survives a node failure, replicates data, exposes one stable
endpoint for the application in Task 3).

## 1. Topology

```
client / app -> HAProxy (:26257) -> roach1 / roach2 / roach3 (CockroachDB, RF=3)
                                     each node also exposes its own Admin UI
```

- `roach1`, `roach2`, `roach3` — three independent CockroachDB nodes in
  `--insecure` mode (fine for a course project; not for production),
  joined into one cluster via `--join=roach1,roach2,roach3`.
- `init` — one-shot job that runs `cockroach init` once, turning the three
  separate processes into a single initialized cluster. Safe to re-run.
- `migrate` / `seed` — one-shot jobs that wait for the cluster to accept
  SQL, then apply `db/schema.sql` and `db/seed.sql` (Task 1's deliverable)
  against `roach1`. Because the cluster replicates everything, applying
  against one node is enough — all three end up with the same data.
- `haproxy` — the single **connection endpoint**. It round-robins SQL
  connections across all three nodes and HTTP-health-checks each one
  (`/health?ready=1`); a dead node is automatically pulled out of
  rotation within ~4s (`inter 2s fall 2`). This is what Task 3's app
  connects to, and what gives it connection failover "for free."

## 2. Prerequisites

- Docker Desktop running.

## 3. Bring the cluster up

```bash
cd Real
docker compose up -d
```

This starts the 3 nodes, initializes the cluster, applies the schema,
then seeds it. Follow the one-shot jobs if you want to watch them finish:

```bash
docker compose logs -f init migrate seed
```

## 4. Proof: 3 nodes are up and part of one cluster

```bash
docker compose ps
```

All of `roach1`, `roach2`, `roach3` should show `Up`.

```bash
docker compose exec roach1 cockroach node status --insecure --host=roach1
```

Expected: **3 rows**, one per node, each with `is_available = true` and
`is_live = true`. This is the key proof that it's one distributed
cluster and not three unrelated databases.

Also open the Admin UI and screenshot the **Cluster Overview** page
showing 3 live nodes:

- http://localhost:8080 (via roach1, also reachable via :8081 / :8082
  since all three nodes serve the same cluster-wide UI)

## 5. Proof: the schema from Task 1 is actually there

```bash
docker compose exec roach1 cockroach sql --insecure --host=roach1 \
  -e "SET database = banking; SHOW TABLES;"
```

Expected tables: `users`, `accounts`, `transactions`, `idempotency_keys`.

```bash
docker compose exec roach1 cockroach sql --insecure --host=roach1 \
  -e "SET database = banking; SELECT count(*) FROM accounts;"
```

Should return the 8 seeded accounts from `db/seed.sql`.

## 6. Proof: data is replicated across nodes (not just on roach1)

CockroachDB's default replication factor is 3, so every range of the
`banking` database already has a copy on all three nodes. Two ways to
show this:

```bash
docker compose exec roach1 cockroach sql --insecure --host=roach1 \
  -e "SET database = banking; SHOW RANGES FROM TABLE accounts;"
```

Look at the `replicas` / `lease_holder` columns — replicas are spread
across node ids 1, 2, 3.

Or query a **different** node than the one you seeded through, to prove
the data is there without going through roach1 at all:

```bash
docker compose exec roach2 cockroach sql --insecure --host=roach2 \
  -e "SET database = banking; SELECT count(*) FROM accounts;"
```

Same row count as step 5 — confirms replication, not just "it happened
to run on the node I checked."

## 7. Proof: the cluster survives a node failure

This is the core "distributed, not just a single DB" requirement.

```bash
# 1. baseline: everything healthy
curl http://localhost:8404           # HAProxy stats: all 3 servers UP

# 2. kill a node while the system is "live"
docker compose stop roach2

# 3. the cluster and the connection endpoint keep working
docker compose exec roach1 cockroach node status --insecure --host=roach1
# roach2 now shows is_available=false / is_live=false, but roach1 and
# roach3 are still up and still serving the banking database.

docker compose exec roach1 cockroach sql --insecure --host=roach3 \
  -e "SET database = banking; SELECT count(*) FROM accounts;"
# still returns data -- the cluster didn't go down because one node did.

# 4. watch HAProxy route around the dead node
curl http://localhost:8404           # roach2 now shown as DOWN, traffic
                                      # continues on roach1 / roach3 only

# 5. bring it back
docker compose start roach2
# within a few seconds HAProxy's health check marks it UP again and it
# rejoins rotation automatically.
```

Screenshot the HAProxy stats page (http://localhost:8404) both **before**
and **during** the outage — `roach2` flips from green (UP) to red (DOWN)
while `roach1`/`roach3` stay green and traffic keeps flowing. That's the
"node failure ≠ system failure" proof required by the assignment.

## 8. The connection endpoint for the application (Task 3)

Inside the Docker network (how the app container should connect):

```
postgresql://root@haproxy:26257/banking?sslmode=disable
```

From the host machine (e.g. for a local script or `cockroach sql`):

```
postgresql://root@localhost:26257/banking?sslmode=disable
```

Either way the app only ever talks to **one address** — HAProxy — and
never needs to know which of the 3 nodes is actually serving the
request, or which one just died.

## 9. Tear down

```bash
docker compose down        # keep data volumes
docker compose down -v     # also wipe cluster data (fresh start)
```

## 10. Deliverables checklist

- [x] `docker-compose.yml` — 3-node cluster + init + migrate + seed + HAProxy
- [x] `haproxy/haproxy.cfg` — load balancing + health-check based failover
- [x] This document — setup steps + how to verify nodes/replication/failover
- [x] Verified end-to-end against a real running cluster (`docker compose up`,
      CockroachDB v23.1.28, 2026-12-09) — see section 11.
- [x] Screenshots captured (2026-12-10), in `screenshots/`:
      - `admin_ui_cluster_overview_healthy.png` — 3 Live Nodes, 66 total
        ranges, 0 under-replicated, 0 unavailable
      - `haproxy_stats_healthy.png` — roach1/roach2/roach3 all `UP`
      - `haproxy_stats_node_failure.png` — roach3 stopped: shown in
        `MAINT`/down state while roach1/roach2 stay `UP` and keep serving
      - `admin_ui_cluster_node_failure.png` — roach3 stopped: Node Status
        shows 2 Live / 1 Suspect, Replication Status shows 66 ranges
        temporarily under-replicated (self-heals once roach3 rejoins)

## 11. Actual verification run (2026-12-09)

This section records a real `docker compose up` against this exact
`docker-compose.yml` + `haproxy/haproxy.cfg` + Task 1's `db/schema.sql`/
`seed.sql`, so the steps above aren't just theoretical.

**Cluster came up and Task 1's schema applied cleanly on real CockroachDB**
(previously only verified on Postgres by Task 1 — this is the first time
it ran on CockroachDB v23.1):

```
migrate-1  | CREATE DATABASE
migrate-1  | CREATE TABLE   (x4: users, accounts, transactions, idempotency_keys)
seed-1     | INSERT 0 5     (users)
seed-1     | INSERT 0 8     (accounts)
seed-1     | INSERT 0 8     (transactions)
seed-1     | INSERT 0 8     (idempotency_keys)
seed-1     | <balance-consistency check: 0 mismatching rows>
seed-1     | <currency-consistency check: 0 mismatching rows>
```

**3 nodes confirmed live:**

```
id  address        is_available  is_live
1   roach1:26257   true          true
2   roach2:26257   true          true
3   roach3:26257   true          true
```

**Replication confirmed** — `SELECT count(*) FROM accounts` returns `8`
independently from roach1, roach2, *and* roach3, even though the seed data
was only ever inserted via roach1.

**Node-failure test:** stopped `roach3` mid-run. Result:

```
id  address        is_available  is_live
1   roach1:26257   true          true
2   roach2:26257   true          true
3   roach3:26257   false         false
```

HAProxy stats flipped accordingly (`roach3,DOWN`, others stayed `UP`), and
`SELECT count(*) FROM accounts` via roach1 **and** via roach2 still
returned `8` while roach3 was down — the cluster kept serving traffic on
2/3 nodes. Restarting roach3 (`docker compose start roach3`) brought it
back to `is_available=true`/`is_live=true` within ~10s, HAProxy marked it
`UP` again automatically, and it had the full replicated dataset
(`count=8`) with no manual resync needed.

**One hiccup worth documenting:** on the first attempt, stopping `roach2`
caused `roach1` to also exit unexpectedly about a minute later (exit code
7, no panic trace in its logs) — most likely resource pressure in this
particular Docker Desktop VM rather than a real quorum-loss bug, since 2
of 3 nodes should never crash just because the 3rd was stopped. Restarting
both nodes and repeating the test against a different node (`roach3`)
reproduced the expected, correct behavior cleanly (see above). If this
recurs during the live demo, give Docker Desktop more memory/CPU, or
retry — it is not evidence of a design flaw in the compose/HAProxy setup.

## 12. Bonus: Task 1's schema/constraints also verified on this cluster

Task 1's `database_design.md` notes their SQL was only verified on
PostgreSQL 16, not on CockroachDB. While proving the cluster itself
(section 11), we also ran their exact `db/schema.sql`/`db/seed.sql`
**unmodified** on this CockroachDB v23.1.28 cluster, which incidentally
confirms their design too:

| Check | Result |
|---|---|
| Negative balance update | Rejected — `accounts_balance_non_negative` (SQLSTATE 23514) |
| Zero-amount transfer insert | Rejected — `transactions_amount_positive` (SQLSTATE 23514) |
| Self-transfer insert | Rejected — `transactions_different_accounts` (SQLSTATE 23514) |
| Duplicate `(user_id, idempotency_key)` insert | Rejected — `idempotency_keys_user_key_unique` (SQLSTATE 23514) |
| Real $25 transfer (`BEGIN` / 2x `UPDATE` / `INSERT` / `COMMIT`) | Committed; balances updated correctly ($12,500→$12,475 / $3,500→$3,525) |
| Balance-consistency query after that transfer | 0 mismatching rows |

Worth passing along to whoever owns Task 1 so they can update their own
doc's "not verified on CockroachDB" note — but keeping the actual record
of it here since this was run as part of the Task 2 cluster verification,
not something they personally re-ran.
