# Fault Injection Report

**Project:** KZT Wallet & Ledger — CSS4004 Distributed Systems  
**Successful run:** 2026-12-01 18:27:04 +05:00  
**Environment:** `wallet-fault` (benchmark Compose environment)

## 1. Objective and methodology

Validate service availability and financial correctness under individual API node, Redis and PostgreSQL outages. The financial test uses two synthetic wallets, each initially funded with KZT 100,000, and transfers of KZT 1. The reported run identifier is `284a948da91b4d7994839281ca5e6eca`.

The test runner checks HTTP responses, wallet balances, an idempotent replay, and database ledger invariants after the scenarios. The final JSON reports `passed: true`, `error: null`, and verifier exit code 0.

## 2. Initial failure and remediation

The earlier run completed the normal transfer but timed out after approximately 20 seconds when requesting a balance with API-1 stopped. The runner restored API-1 and exited with code 1. Subsequent scenarios were not executed. Its final invariant check also returned false; that alone does not establish money loss, because the run did not complete the expected six transfers.

The benchmark NGINX configuration was revised to use bounded upstream connection, send and read timeouts and passive upstream failure handling. The proposed configuration uses a 2-second connection timeout, 10-second send/read timeouts, two upstream attempts, and `max_fails=1 fail_timeout=10s`. Unconditional retries of already forwarded non-idempotent POST requests were not enabled. The subsequent financial run passed. This is evidence of improvement after the configuration change, not an isolated causal proof of the original timeout's root cause. The exact deployed configuration should be checked against the committed file.

## 3. Observed results

| Scenario | Observed HTTP status | Wallet A after (KZT) | Wallet B after (KZT) | Result |
|---|---:|---:|---:|---|
| FT-01 Normal transfer | 201 | 99,999 | 100,001 | PASS |
| FT-02 API-1 stopped | 201 | 99,998 | 100,002 | PASS |
| FT-03 API-2 stopped | 201 | 99,997 | 100,003 | PASS |
| FT-04 Redis stopped | 201 | 99,996 | 100,004 | PASS |
| FT-05 Database outage health | Live 200; Ready 503 | — | — | PASS |
| FT-05 Rejected transfer | 503 | 99,996 | 100,004 | PASS |
| FT-06 Database recovery transfer | 201 | 99,995 | 100,005 | PASS |
| FT-07 Initial transfer and idempotent replay | 201; 201 | 99,994 | 100,006 | PASS |
| FT-08 Ledger invariants | Verifier exit 0 | — | — | PASS |

All nine recorded checks passed across eight numbered scenarios. During the database outage, the rejected transfer produced no net balance change after recovery. Replaying the successful idempotent request left both balances unchanged.

## 4. Financial invariants

| Metric | Observed value |
|---|---:|
| Wallets | 2 |
| Unique posted transfers | 6 |
| Ledger entries | 12 |
| Initial total (KZT) | 200,000.00 |
| Final total (KZT) | 200,000.00 |
| Difference (KZT) | 0.00 |
| Reported violations | 0 |

The reported database verifier passed. These results demonstrate conservation of funds and no duplicate debit in the tested replay scenario.

## 5. Architectural interpretation and limitations

- The successful transfers with each individual API node stopped demonstrate application-tier failover in the tested environment.
- The successful transfer with Redis stopped demonstrates continued financial operation for this scenario, not that every Redis-dependent feature remains available.
- PostgreSQL unavailability results in readiness failure and rejection of the tested financial operation. Recovery allows transfers to resume.
- PostgreSQL and NGINX remain potential single points of failure; this experiment does not establish full-system high availability.
- The tests use deliberate service stops and a small synthetic workload. They do not establish behavior during mid-commit crashes, arbitrary network partitions, simultaneous outages, or sustained load during failures.
- Recovery time objectives and failover latency distributions were not measured in the supplied JSON.
- Previous benchmark results were obtained before this NGINX change; a control benchmark is recommended before claiming post-change performance.
- Results apply to the benchmark Compose environment. Equivalent behavior in the main deployment must be verified separately if its configuration differs.

## 6. Evidence and conclusion

Primary evidence: `docs/evidence/financial-fault-results.json` (successful run supplied by the project operator). Retain `docs/evidence/financial-fault-before-fix.json` if available, and commit the actual benchmark NGINX configuration and test runner for reproducibility. Automated test evidence previously reported 37 passing tests and 82.68% coverage; those are separate from these fault-injection checks.

**Conclusion:** All nine financial fault-injection checks in the successful run passed, with six posted transfers, twelve ledger entries, unchanged total funds, and zero reported invariant violations. This demonstrates financial correctness under the specific failure and recovery scenarios tested, without claiming universal fault tolerance.
