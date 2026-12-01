# KZT Wallet & Ledger System

A practical CSS4004 final project: a secure, double-entry KZT wallet service built with FastAPI, PostgreSQL, SQLAlchemy 2, Redis, Alembic, Docker Compose, and two API nodes behind Nginx.

## Quick start

1. Copy `.env.example` to `.env` and replace development secrets before any non-local use.
2. Run `docker compose up --build`.
3. Open Swagger UI at http://localhost/docs and health at http://localhost/health/live.
4. Seed the demo accounts: `docker compose exec api-1 python scripts/seed.py`.

Migrations run in the dedicated `migrate` Compose service before the API nodes start (`alembic upgrade head`). Application startup and the seed script do not create schema objects. PostgreSQL stores authoritative balances, ledger entries, idempotency records, refresh-token records, and audit logs; Redis implements application rate limiting with graceful degradation; balance reads use PostgreSQL directly. Refresh-token records exist in the schema, but a refresh endpoint is not implemented.

## Main endpoints

- `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`
- `GET /api/v1/wallets/me`, `POST /api/v1/wallets`, `GET /api/v1/wallets/{wallet_id}`, `GET /api/v1/wallets/{wallet_id}/balance`
- `GET /api/v1/wallets/{wallet_id}/transactions` (pagination and debit/credit filter)
- `POST /api/v1/transfers` with required `Idempotency-Key`, `GET /api/v1/transfers/{transfer_id}`
- `GET /api/v1/ledger/entries`
- Admin: `GET /api/v1/admin/users`, `GET /api/v1/admin/wallets`, `GET /api/v1/admin/audit-logs`, `PATCH /api/v1/wallets/{wallet_id}/freeze`, `PATCH /api/v1/wallets/{wallet_id}/unfreeze`
- `GET /health/live`, `GET /health/ready`, `GET /metrics`

All artifacts are in English. See `docs/` for the HLD, LLD, ERD, CAP/PACELC analysis, benchmark plan, defense notes, slides outline, and measured benchmark and fault-injection reports.

## Local checks

```bash
python -m compileall app alembic scripts tests
pytest -m "not integration and not concurrency and not fault_injection"
```

Database-backed tests are marked and require the services from Docker Compose.

## Full test suite and coverage (isolated PostgreSQL)

Run these commands from the project directory in PowerShell or a shell:

```powershell
docker compose -p wallet-tests -f compose.test.yml up --build --abort-on-container-exit --exit-code-from tests
```

The test database is disposable (`wallet_test`, tmpfs), separate from the demo stack. The test suite migrates it and resets its tables before each database test. Do not point test URLs at the demo database. The command exits nonzero if any test fails or application statement coverage is below 80%. The HTML report is exported to `test-results/htmlcov/index.html`:

```powershell
Start-Process .\test-results\htmlcov\index.html
docker compose -p wallet-tests -f compose.test.yml down
```

For a local run without PostgreSQL, database-backed tests are explicitly skipped; this is NOT the acceptance run. Redis fault tests inject exceptions in the Redis client, and the readiness test injects a database connection failure. They do not claim actual container outages. To demonstrate real failover on a separate disposable demo stack, stop one API, verify a real authenticated request through nginx, restart it; repeat with Redis and confirm balance and transfer behavior. Stop PostgreSQL and verify readiness returns 503 and a financial request does not succeed; restore PostgreSQL and verify persisted balances. Record actual outputs. Measured evidence from 2026-12-01 is available in `docs/evidence/`, `docs/BENCHMARK_REPORT.md` and `docs/FAULT_INJECTION_REPORT.md`.

## Verified local results and limitations

- 37 automated tests passed; application statement coverage 82.68% (ledger service 35%).
- Five benchmark runs recorded 19,418 requests and zero failures. Read/transfer p95 targets were met through 50 users, but not at 100 users. The benchmarks used relaxed rate limits before the NGINX failover change.
- Nine financial fault checks passed in the isolated benchmark environment; six unique transfers, twelve ledger entries and unchanged total funds of KZT 200,000.
- The normal NGINX configuration now uses equivalent upstream timeout settings while retaining edge rate limiting; it requires separate runtime validation. PostgreSQL and NGINX are single points of failure. `/metrics` is a status stub, not full telemetry. TLS and production secret management are outside the demo scope.

## AI usage disclosure — review before submission

ChatGPT assisted with code and test revisions, benchmark and fault-injection scripts, troubleshooting, analysis of supplied outputs, and documentation. The project operator executed the reported local Docker tests and supplied their results. The team must review this statement, verify the final code and accurately record each member's own contributions before submission.
