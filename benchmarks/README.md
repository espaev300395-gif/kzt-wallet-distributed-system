# Reproducible local load benchmarks

Use a dedicated benchmark stack, not a production or demo database. It uses its own Compose project `wallet-bench`, database `wallet_benchmark`, Redis and localhost-only NGINX port 8080. NGINX throttling is disabled and API throttling is raised to 1,000,000/min **only in this stack** to measure application capacity rather than the default limiter. The normal stack is unchanged. Never deploy these benchmark settings. All users and starting balances are synthetic, created directly in the database as opening-balance fixtures, not real deposits.

From the repository root in PowerShell:

```powershell
python -m venv .venv-benchmarks
.\.venv-benchmarks\Scripts\python.exe -m pip install -r benchmarks/requirements.txt
.\.venv-benchmarks\Scripts\python.exe -m pip check
powershell -ExecutionPolicy RemoteSigned -File benchmarks/run.ps1 -Scenario baseline
```

Run `-Scenario all` for the four profiles or use `normal`, `high`, `stress` individually. The script starts the isolated stack, waits for readiness, seeds two independent users and funded KZT wallets per virtual user, runs single-process Locust, verifies persisted balances and two correct ledger entries per transfer, and saves CSV, HTML, nginx logs, environment information and JSON invariant results in a timestamped results folder. Do not run multiple benchmark processes concurrently against the same manifest. Each run seeds a fresh cohort, so old rows accumulate; use a fresh benchmark stack for comparable clean trials. The request mix is probabilistic: 70% balance reads, 20% one-KZT transfers (alternating direction), 10% ledger reads; each user waits 0.5–1.5 seconds between requests. Setup logins and ramp-up are included in the run; interpret the per-endpoint rows separately. No separate warmup is performed by these short profiles. The original longer benchmark plan (10/100/500 users, warmup and 10-minute runs) is not fulfilled by this smoke/capacity suite; extend and rerun if required. This workload uses disjoint wallet pairs; concurrency correctness under contention is separately tested by pytest.

| Profile | Users | Spawn/s | Duration |
|---|---:|---:|---:|
| Baseline | 10 | 2 | 60s |
| Normal | 25 | 5 | 120s |
| High | 50 | 10 | 120s |
| Stress | 100 | 10 | 180s |

Record per-route p50/p95/p99, requests/s and failures from `_stats.csv`, error details from `_failures.csv`, and total balance and ledger invariants from `-invariants.json`. Inspect nginx logs for both upstream addresses. The resource snapshot is after the run, not peak usage. Do not claim measured peak CPU, lock wait metrics, or sustained steady-state throughput from this snapshot. The original plan targets p95 <300 ms reads and <500 ms transfers at selected capacity; report actual values, not invented results. A successful script exit verifies no reported Locust failures and ledger invariants; it does not automatically enforce latency or throughput targets. Reconcile persisted transfer counts against successful POST transfer counts (a timeout may commit despite a failed HTTP response).

Stop benchmark containers after use:

```powershell
docker compose -p wallet-bench -f compose.benchmark.yml down
```

Only if you intentionally want to delete **the benchmark database**, use `down -v` with these exact project and file arguments. Never delete the normal project volumes.

Commit scripts, pinned requirements, CSV and summarized JSON/Markdown evidence, not virtual environments, accounts manifest, HTML or verbose logs. Actual benchmark results are not included in this source package.
