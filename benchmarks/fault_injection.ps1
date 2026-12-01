$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$base = 'http://127.0.0.1:8080'
$results = 'benchmarks/results/accounts.json'
$report = 'docs/evidence/financial-fault-results.json'
$checks = New-Object 'System.Collections.Generic.List[object]'
function DC {
    & docker compose -p wallet-fault -f compose.benchmark.yml @args
    if ($LASTEXITCODE -ne 0) { throw 'Docker Compose command failed' }
}
function Request($method, $path, $headers, $body) {
    $tmp = [IO.Path]::GetTempFileName()
    $inputFile = [IO.Path]::GetTempFileName()
    try {
        $cmd = @('-sS','--max-time','20','-o',$tmp,'-w','%{http_code}','-X',$method,"$base$path")
        if ($headers) { foreach ($k in $headers.Keys) { $cmd += @('-H',"${k}: $($headers[$k])") } }
        if ($null -ne $body) {
            [IO.File]::WriteAllText($inputFile,($body | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding($false)))
            $cmd += @('-H','Content-Type: application/json','--data-binary',"@$inputFile")
        }
        $code = & curl.exe @cmd
        $rc = $LASTEXITCODE
        $data = $null
        try { $data = Get-Content $tmp -Raw | ConvertFrom-Json } catch {}
        return @{ code = [int]($code -join ''); data = $data; transport = $rc }
    } finally { Remove-Item $tmp,$inputFile -Force -ErrorAction SilentlyContinue }
}
function Ready {
    for ($i=0; $i -lt 30; $i++) {
        try { $r = Request GET '/health/ready' $null $null; if ($r.code -eq 200) { return } } catch {}
        Start-Sleep -Seconds 2
    }
    throw 'Readiness did not recover'
}
function Record($name,$pass,$detail) {
    $checks.Add([ordered]@{test=$name; passed=[bool]$pass; detail=$detail})
    Write-Host "$name : $pass"
}
function Balances {
    $a = Request GET "/api/v1/wallets/$($pair[0].wallet_id)/balance" $auth[0] $null
    $b = Request GET "/api/v1/wallets/$($pair[1].wallet_id)/balance" $auth[1] $null
    if ($a.code -ne 200 -or $b.code -ne 200 -or $null -eq $a.data.balance -or $null -eq $b.data.balance) { throw 'Balance request failed' }
    return @([decimal]$a.data.balance,[decimal]$b.data.balance)
}
function SendTransfer($key) {
    $h = @{Authorization=$auth[0].Authorization; 'Idempotency-Key'=$key}
    Request POST '/api/v1/transfers' $h $payload
}
function TransferCheck($name) {
    $before = Balances
    $r = SendTransfer ([guid]::NewGuid().ToString('N'))
    $after = Balances
    $ok = ($r.code -eq 201 -and $r.data.status -eq 'posted' -and $after[0] -eq ($before[0]-1) -and $after[1] -eq ($before[1]+1))
    Record $name $ok @{http=$r.code; before=$before; after=$after}
}
function Restore($service) {
    DC start $service | Out-Host
    if ($service -eq 'postgres') {
        for ($i=0;$i -lt 30;$i++) {
            & docker compose -p wallet-fault -f compose.benchmark.yml exec -T postgres pg_isready -U wallet -d wallet_benchmark | Out-Null
            if ($LASTEXITCODE -eq 0) { break }; Start-Sleep -Seconds 2
        }
    }
    Start-Sleep -Seconds 5
    Ready
}
$backup = $null
$active = $null
$seeded = $false
$invariants = $null
$failure = $null
New-Item -ItemType Directory -Force 'docs/evidence' | Out-Null
try {
    DC ps | Out-Host
    Ready
    if (Test-Path $results) { $backup = [IO.Path]::GetTempFileName(); Copy-Item $results $backup -Force }
    DC exec -T api-1 python -m benchmarks.prepare --isolated-benchmark 1 | Out-Host
    $seeded = $true
    $pair = (Get-Content $results -Raw | ConvertFrom-Json).pairs[0]
    $auth = @()
    foreach ($a in $pair) {
        $r = Request POST '/api/v1/auth/login' $null @{email=$a.email;password='BenchmarkOnly123!'}
        if ($r.code -ne 200 -or -not $r.data.access_token) { throw 'Synthetic login failed' }
        $auth += @{Authorization="Bearer $($r.data.access_token)"}
    }
    $payload = @{sender_wallet_id=$pair[0].wallet_id;receiver_wallet_id=$pair[1].wallet_id;currency='KZT';amount='1.00'}
    $initial = Balances
    if ($initial[0] -ne 100000 -or $initial[1] -ne 100000) { throw 'Unexpected initial balances' }
    TransferCheck 'FT-01 normal transfer'
    foreach ($svc in @('api-1','api-2','redis')) {
        $active = $svc
        DC stop $svc | Out-Host
        DC ps -a | Out-Host
        if ($svc -ne 'redis') { Ready }
        TransferCheck "Transfer with $svc stopped"
        Restore $svc
        $active = $null
    }
    $before = Balances
    $active = 'postgres'
    DC stop postgres | Out-Host
    $live = Request GET '/health/live' $null $null
    $ready = Request GET '/health/ready' $null $null
    $r = SendTransfer ([guid]::NewGuid().ToString('N'))
    Record 'FT-05 database outage health' ($live.code -eq 200 -and $ready.code -eq 503) @{live=$live.code;ready=$ready.code}
    Restore postgres
    $active = $null
    $after = Balances
    Record 'FT-05 rejected transfer and unchanged balances' ($r.code -ge 400 -and $r.code -lt 600 -and $after[0] -eq $before[0] -and $after[1] -eq $before[1]) @{http=$r.code;transport=$r.transport;before=$before;after=$after}
    TransferCheck 'FT-06 transfer after database recovery'
    $before = Balances
    $key = [guid]::NewGuid().ToString('N')
    $first = SendTransfer $key
    $middle = Balances
    $second = SendTransfer $key
    $after = Balances
    Record 'FT-07 idempotent replay' ($first.code -eq 201 -and $first.data.status -eq 'posted' -and $second.code -in @(200,201) -and $second.data.status -eq 'posted' -and $middle[0] -eq ($before[0]-1) -and $middle[1] -eq ($before[1]+1) -and $after[0] -eq $middle[0] -and $after[1] -eq $middle[1]) @{first_http=$first.code;replay_http=$second.code;before=$before;after_first=$middle;after_replay=$after}
} catch {
    $failure = $_.Exception.Message
    Write-Warning $failure
} finally {
    if ($active) { try { Restore $active } catch { $failure = "$failure; recovery failed: $active" } }
    if ($seeded) {
        try {
            $raw = & docker compose -p wallet-fault -f compose.benchmark.yml exec -T api-1 python -m benchmarks.verify
            $rc = $LASTEXITCODE
            $invariants = ($raw -join "`n") | ConvertFrom-Json
            Record 'FT-08 database ledger invariants' ($rc -eq 0 -and $invariants.passed -eq $true -and $invariants.posted_transfers -eq 6 -and $invariants.ledger_entries -eq 12) @{verifier_exit=$rc;expected_transfers=6;expected_entries=12}
        } catch { $failure = "$failure; invariant verification failed" }
    }
    if ($backup) { Copy-Item $backup $results -Force; Remove-Item $backup -Force }
    elseif ($seeded) { Remove-Item $results -Force -ErrorAction SilentlyContinue }
    $passed = ($null -eq $failure -and $checks.Count -eq 9 -and @($checks | Where-Object { -not $_.passed }).Count -eq 0)
    $out = [ordered]@{timestamp=(Get-Date -Format o);environment='wallet-fault';passed=$passed;error=$failure;checks=$checks.ToArray();invariants=$invariants}
    $out | ConvertTo-Json -Depth 12 | Set-Content -Path $report -Encoding UTF8
    Write-Host "Report: $report"
}
if (-not $passed) { exit 1 }
exit 0
