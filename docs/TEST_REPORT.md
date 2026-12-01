# Test Report

## Recorded acceptance run — 2026-12-01

- 37 passed in 9.23 seconds; exit code 0.
- Statement coverage 82.68%; required minimum 80%.
- Ledger service coverage 35%; overall coverage does not establish exhaustive financial branch testing.
- Evidence: `evidence/test-results.txt`.

Reproduce with `docker compose -p wallet-tests -f compose.test.yml up --build --abort-on-container-exit --exit-code-from tests`. This uses a separate disposable database.

## Real service outages

The later isolated benchmark deployment passed all nine financial checks across eight scenarios; see `FAULT_INJECTION_REPORT.md` and `evidence/financial-fault-results.json`. The primary deployment NGINX change requires separate runtime verification. These are historical measurements, not a rerun of the current revision.
