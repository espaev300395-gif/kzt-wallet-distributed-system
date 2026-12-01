# High-Level Design

## Scope
The service manages KZT wallets and immutable double-entry transfer records. PostgreSQL is the source of truth; Redis is an optional rate-limiting dependency. Two stateless FastAPI nodes sit behind Nginx.

## Components
- Nginx: reverse proxy, load balancing, edge request limiting.
- API nodes: JWT authentication, RBAC dependency, validation, ledger application service.
- PostgreSQL: normalized entities, durable idempotency, row locks, transactional balance updates.
- Redis: application rate limiting with fail-open behavior; correctness never depends on it.

## Consistency
A transfer locks both wallet rows in deterministic query order , validates currency/funds, updates balances, and writes exactly two ledger entries in one transaction. Idempotency is unique per user and key.

## Security
Passwords use Argon2id through pwdlib. JWTs are short-lived and signed with an environment secret. Compose includes local development defaults; replace them before non-local deployment. Production should place TLS and a managed secret store in front of the stack.
