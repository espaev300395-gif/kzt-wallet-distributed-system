# Benchmark report — pending execution

## Environment
- Date / commit: TBD
- Docker CPU / RAM: TBD
- Locust: 2.47.0
- Architecture: two FastAPI nodes behind NGINX, PostgreSQL, Redis; isolated benchmark stack, relaxed throttling.

## Results (populate from actual CSV)
| Profile | Users | RPS | Failure rate | Balance p95 ms | Transfer p95 ms | Ledger p95 ms | Invariants |
|---|---:|---:|---:|---:|---:|---:|---|
| Baseline | 10 | TBD | TBD | TBD | TBD | TBD | TBD |
| Normal | 25 | TBD | TBD | TBD | TBD | TBD | TBD |
| High | 50 | TBD | TBD | TBD | TBD | TBD | TBD |
| Stress | 100 | TBD | TBD | TBD | TBD | TBD | TBD |

Record p50 and p99 per endpoint in the attached CSV. Compare against the existing plan targets (read p95 <300 ms, transfer p95 <500 ms); state any failed target. Record the actual error count, observed upstream distribution and persisted transfer/ledger counts. This is a short ramp-inclusive benchmark, not the long steady-state profile in BENCHMARK_PLAN.md. Resource snapshots do not measure peak utilization.

No measurements have been performed in the packaging environment.
