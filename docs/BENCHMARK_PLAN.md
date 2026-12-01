# Benchmark Plan

## Workload
- 70% balance reads, 20% transfers, 10% ledger reads.
- 10, 100 and 500 concurrent clients; 5-minute warmup and 10-minute measurement.
- Payloads: KZT amounts from 1.00 to 100,000.00; valid JWT and unique idempotency keys.

## Measurements
Record throughput, p50/p95/p99 latency, HTTP errors, PostgreSQL locks, transaction duration, CPU/memory, and Redis hit/degradation rates. Verify sum of debit entries equals sum of credit entries and no balance becomes negative.

## Tools and acceptance
Use k6 or Locust against Nginx. Target p95 under 300 ms for reads and under 500 ms for transfers at the selected course capacity; zero lost/double-applied transfers and zero invariant violations are mandatory.
