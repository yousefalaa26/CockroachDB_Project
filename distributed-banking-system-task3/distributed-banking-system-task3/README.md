# Distributed Banking System

Distributed banking transfer application for Distributed Database Systems (Alexandria University, Fall 2026). The project uses FastAPI, psycopg 3, and a three-node CockroachDB v23.1 cluster with HAProxy as the SQL endpoint.

## Project layout

- `app/` - FastAPI routes and banking services
- `db/` - CockroachDB schema and seed data
- `docs/task-1/` - database design and ERD
- `docs/task-2/` - cluster setup notes and recorded cluster screenshots
- `haproxy/`, `docker-compose.yml` - three-node cluster and connection endpoint
- `docs/distributed-banking-system-report.pdf` - project report

## Start the database cluster

Prerequisite: Docker Desktop with Compose.

```powershell
docker compose up -d
docker compose ps
docker compose exec roach1 cockroach node status --insecure --host=roach1
```

The Compose setup initializes three CockroachDB v23.1.28 nodes, applies `db/schema.sql`, loads `db/seed.sql`, and exposes HAProxy SQL on `localhost:26257`. CockroachDB Admin UI is available at `http://localhost:8080`; HAProxy stats are at `http://localhost:8404`.

## Run the API locally

Create a Python environment and install dependencies:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

The local `.env.example` connects to `localhost:26257`. Keep `.env` local; it is excluded from Git. API docs are available at `http://localhost:8000/docs`.

## Exercise the included workloads

```powershell
python tests/test_concurrent_insertions.py
locust -f locustfile.py --host http://127.0.0.1:8000
```

The team reports a concurrent transfer run with 20/20 successes, 20 unique transaction IDs and conserved combined balances (6,000 before and after). The reported Locust run used 20 users and completed 1,874 requests with 0 failures, 10.45 ms average response time, 24 ms p95 and 13 RPS. Attach the raw output/export to make these summaries reproducible. The current Locust workload is primarily read-oriented. The API's transaction retry wrapper handles CockroachDB serialization failures; connection exceptions are not retried in the current application code.

## Node outage demonstration

Use the procedure in `docs/task-2/cluster_setup.md`. Stop one node while sending API requests, observe HAProxy stats and node status, then restart it. Save fresh screenshots and request/test output for the final demonstration. The screenshots currently in `docs/task-2/screenshots/` document the reference cluster run.
