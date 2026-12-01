# Low-Level Design

## Request flow
1. OAuth2 bearer token is decoded and user loaded from PostgreSQL.
2. Pydantic validates amount, currency, UUID and description.
3. `Idempotency-Key` is hashed with canonical JSON. Existing matching records return the original transfer.
4. Sender and receiver wallets are selected `FOR UPDATE`; balance, currency and self-transfer rules are checked.
5. Balances, transfer, two ledger entries and idempotency record commit atomically.

## Error policy
400 invalid business input, 401 missing/invalid token, 403 role denial, 404 missing resource, 409 funds or idempotency conflict, 503 readiness failure. PostgreSQL failures roll back the transaction.

## Operations
The dedicated `migrate` Compose service runs `alembic upgrade head` before API startup. Uvicorn starts the API; its lifespan closes database and Redis resources on shutdown and does not create tables.
