# Test and reliability update

- Replaced placeholder tests with real database-backed API/concurrency tests and dependency-failure tests.
- Added security, rate-limit, wallet, ledger, admin, idempotency and rollback assertions.
- Test stack uses the same PostgreSQL migration as production, with a disposable isolated database.
- Transfer now commits the transaction already opened by authentication; idempotency insertion happens inside the savepoint; failures roll back.
- UUID path/filter types, wallet history serialization, inactive login and readiness error handling corrected.
- Removed build artifacts and excluded local secrets from Docker build context. Development fallback JWT secret must be replaced before any non-local deployment.
- Verification in the editing environment: Python compilation succeeded. Full pytest/coverage could not be run because Docker and required packages were unavailable and dependency installation had no network access. The 80% threshold is enforced by the test command, not a claimed achieved result.
- Actual container fault-injection and clean startup still need verification on the user's machine. Mocked Redis/connection tests are not equivalent to full live failure tests.
