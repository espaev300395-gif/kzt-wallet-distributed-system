# Benchmark Plan

## Executed short-duration profiles

| Profile | Users | Spawn/s | Duration |
|---|---:|---:|---:|
| Baseline | 10 | 2 | 60s |
| Normal | 25 | 5 | 120s |
| High | 50 | 10 | 120s |
| Stress | 100 | 10 | 180s |

Locust uses probabilistic task weights of 70% balance, 20% transfers (KZT 1), and 10% ledger. Each user has a separate wallet pair, with 0.5–1.5 seconds between tasks. Login and ramp-up are included; no separate warmup is excluded. The benchmark environment has relaxed rate limits and is not the normal deployment.

Measure RPS, failures, per-endpoint p50/p95/p99 and database invariants. Read p95 target <= 300 ms; transfer p95 target <= 500 ms; throughput goal 50 RPS; zero financial invariant violations. See BENCHMARK_REPORT.md for measured outcomes. A 500-user run, five-minute warmup and ten-minute steady-state measurement were part of the earlier plan but not performed in the supplied evidence. Peak CPU, lock waits and long-term capacity are unmeasured.

Repeat a control profile after NGINX changes, preserving prior results.
