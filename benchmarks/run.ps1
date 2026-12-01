param([ValidateSet('baseline','normal','high','stress','all')][string]$Scenario = 'baseline')
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$python = Join-Path $PWD '.venv-benchmarks\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Create .venv-benchmarks and install benchmarks/requirements.txt first.' }
function Check-Exit { if ($LASTEXITCODE -ne 0) { throw "Command failed with exit code $LASTEXITCODE" } }
$profiles = @(
    @{name='baseline'; users=10; rate=2; duration='60s'},
    @{name='normal'; users=25; rate=5; duration='120s'},
    @{name='high'; users=50; rate=10; duration='120s'},
    @{name='stress'; users=100; rate=10; duration='180s'}
)
$selected = $profiles | Where-Object { $Scenario -eq 'all' -or $_.name -eq $Scenario }
New-Item -ItemType Directory -Force benchmarks/results | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$out = "benchmarks/results/$stamp"
New-Item -ItemType Directory -Force $out | Out-Null
& docker compose -p wallet-bench -f compose.benchmark.yml up -d --build
Check-Exit
$ready = $false
for ($i=0; $i -lt 60; $i++) {
    try { $r = Invoke-RestMethod -Uri http://localhost:8080/health/ready -TimeoutSec 3; if ($r.status -eq 'ready') { $ready = $true; break } } catch {}
    Start-Sleep -Seconds 2
}
if (!$ready) { throw 'Benchmark stack is not ready. Check Docker logs.' }
& docker version | Out-File "$out/docker-version.txt" -Encoding utf8
& docker info --format '{{.NCPU}} CPUs; {{.MemTotal}} bytes RAM' | Out-File "$out/docker-resources.txt" -Encoding utf8
& $python -m locust --version | Out-File "$out/locust-version.txt" -Encoding utf8
foreach ($p in $selected) {
    $name = $p.name
    $prefix = "$out/$name"
    & docker compose -p wallet-bench -f compose.benchmark.yml exec -T api-1 python -m benchmarks.prepare --isolated-benchmark $p.users
    Check-Exit
    $since = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
    & $python -m locust -f benchmarks/locustfile.py --headless -u $p.users -r $p.rate -t $p.duration --host http://localhost:8080 --csv $prefix --html "$prefix.html" --exit-code-on-error 1 --stop-timeout 15
    $loadExit = $LASTEXITCODE
     $verification = & docker compose -p wallet-bench -f compose.benchmark.yml exec -T api-1 python -m benchmarks.verify
    $verifyExit = $LASTEXITCODE
    $verification | Out-File "$prefix-invariants.json" -Encoding utf8
    $verification | Write-Host
    & docker compose -p wallet-bench -f compose.benchmark.yml logs --no-color --since $since nginx | Out-File "$prefix-nginx.log" -Encoding utf8
    & docker stats --no-stream --format '{{.Name}} {{.CPUPerc}} {{.MemUsage}}' | Out-File "$prefix-resources.txt" -Encoding utf8
    @{scenario=$name; users=$p.users; spawn_rate=$p.rate; duration=$p.duration; load_exit=$loadExit; invariant_exit=$verifyExit; host='http://localhost:8080'; rate_limits='NGINX disabled; API 1000000/min'; includes_login_and_ramp=$true} | ConvertTo-Json | Out-File "$prefix-run.json" -Encoding utf8
    if ($loadExit -ne 0 -or $verifyExit -ne 0) { throw "Scenario $name did not pass. Inspect results in $out before continuing." }
}
Write-Host "Results saved to $out"
