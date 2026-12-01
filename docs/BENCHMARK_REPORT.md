# KZT Wallet & Ledger — Benchmark Report

**Course:** CSS4004 Distributed Systems  
**Measurement date:** 2026-12-01  
**Evidence:** supplied `results.zip`, five timestamped Locust runs.  
**Status:** measured short-duration benchmark; latency targets not met at stress load.

## Environment and methodology

Locust 2.47.0, Python 3.13.2 on Windows; Docker reports 8 CPUs and 8,193,212,416 bytes RAM. Requests target `http://localhost:8080`, the isolated benchmark stack with two backend nodes. NGINX rate limiting was disabled and the API limit was set to 1,000,000/min. These results are not measurements of the default rate-limited deployment. The configured workload mixes balance reads, ledger reads and transfers; aggregate statistics also include setup/login and ramp-up. No separate steady-state warm-up exclusion was recorded.

## Measured results

| Run directory | Users | Duration | Spawn/s | Requests | Failures | RPS | p50 ms | p95 ms | p99 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 20261201-164859 | 10 | 60s | 2 | 541 | 0 | 9.27 | 14 | 140 | 2200 |
| 20261201-165048 | 10 | 60s | 2 | 553 | 0 | 9.47 | 13 | 96 | 2200 |
| 20261201-165227 | 25 | 120s | 5 | 2756 | 0 | 23.33 | 16 | 140 | 2200 |
| 20261201-165655 | 50 | 120s | 10 | 5126 | 0 | 43.19 | 17 | 170 | 4700 |
| 20261201-170115 | 100 | 180s | 10 | 10442 | 0 | 58.23 | 480 | 1600 | 4700 |

Total: 19,418 recorded requests; zero recorded failures. All five run manifests report `load_exit=0` and `invariant_exit=0`. Failure and exception CSV files contain headers only.

## Endpoint latency acceptance

Targets: read p95 <= 300 ms; transfer p95 <= 500 ms. Values below are milliseconds.

| Run | Balance p95 | Ledger p95 | Transfer p95 | Login p95 | Endpoint latency result |
|---|---:|---:|---:|---:|---|
| Baseline 1 | 56 | 70 | 120 | 2400 | PASS |
| Baseline 2 | 41 | 45 | 92 | 2400 | PASS |
| Normal | 99 | 78 | 160 | 3500 | PASS |
| High | 86 | 94 | 200 | 8200 | PASS |
| Stress | 1400 | 1400 | 1700 | 6900 | FAIL |

Login is shown separately and is not covered by the specified read/transfer thresholds. The 50 RPS throughput target is reached at 100 users, but the latency targets are not met simultaneously. No sustainable capacity at both targets is established by these runs.

## Financial integrity

| Run | Wallets | Posted transfers | Ledger entries | Initial and final total (each) | Violations |
|---|---:|---:|---:|---:|---:|
| Baseline 1 | 20 | 110 | 220 | 2,000,000.00 | 0 |
| Baseline 2 | 20 | 104 | 208 | 2,000,000.00 | 0 |
| Normal | 50 | 548 | 1096 | 5,000,000.00 | 0 |
| High | 100 | 1008 | 2016 | 10,000,000.00 | 0 |
| Stress | 200 | 2113 | 4226 | 20,000,000.00 | 0 |

All invariant reports indicate `passed=true`, equal initial/final totals, two ledger entries per posted transfer and an empty violations list. Across independent runs there are 3,883 posted transfers and 7,766 ledger entries. Locust transfer request counts (109, 103, 547, 1007, 2101) differ from database posted counts; the source does not establish the precise cause. Reconcile setup/probe operations and in-flight requests before claiming exact request-to-transfer accounting.

## Load balancing

Counts of upstream address occurrences in the NGINX logs (including non-Locust requests):

| Run | 172.21.0.4:8000 | 172.21.0.5:8000 |
|---|---:|---:|
| Baseline 1 | 273 | 274 |
| Baseline 2 | 278 | 278 |
| Normal | 1386 | 1386 |
| High | 2564 | 2564 |
| Stress | 5258 | 5258 |

Both nodes handled requests with nearly equal distribution. This is load-balancing evidence, not proof of failover.

## Conclusion and remaining work

The system preserved the checked financial invariants in all five runs and recorded no HTTP failures. The read/transfer latency targets were met at tested loads through 50 users; at 100 users latency exceeded targets. Profile CPU, database connection pools, SQL locks and authentication overhead before attributing the slowdown to a specific bottleneck. Repeat at intermediate loads and conduct longer steady-state runs, with production rate limits tested separately. Subsequent financial fault checks and automated tests are recorded in FAULT_INJECTION_REPORT.md and evidence/test-results.txt. A post-change control benchmark remains pending. These results do not establish production availability or long-term capacity.

## Evidence handling

Retain the timestamped stats CSVs, history CSVs, failure/exception CSVs, run and invariant JSONs. Preserve sanitized upstream counts or logs. Do not publish `accounts.json`, credentials, tokens or unsanitized private data. This report was derived from supplied measurements, not a new benchmark execution.
