# Automatické testy Fuanoh nad hotovým buildem.
#   powershell -ExecutionPolicy Bypass -File Tools\run_tests.ps1 -quick              # balanc + feature + quest CZ (~4 min)
#   powershell -ExecutionPolicy Bypass -File Tools\run_tests.ps1 -full               # vše (~15 min)
#   ... -Build "C:\cesta\Fuanoh.exe" -Only quest_en,perf                          # vybrané testy
# Výstup: souhrn OK / FAIL na test, výjimky z logu Unity a klíčové řádky. Návratový kód 0 = vše prošlo, 1 = něco selhalo.
param(
    [switch]$quick,
    [switch]$full,
    [string]$Build = (Join-Path $PSScriptRoot "..\Build\Fuanoh.exe"),
    [string[]]$Only = @(),
    [string]$Out = (Join-Path $env:TEMP "fuanoh_tests"),
    [string]$Mobs = ""      # test "mob": jen vybraná monstra (id oddělená čárkou)
)

if (-not (Test-Path $Build)) { Write-Host "Build nenalezen: $Build (zadej -Build)" -ForegroundColor Red; exit 1 }
$tests = if ($Only.Count -gt 0) { $Only } elseif ($full) { @("balance", "feature", "quest_cs", "quest_en", "valley", "anim", "temple", "look", "perf", "mp", "mp_temple", "pvp", "trade", "v028", "mp_loot", "v029", "mp_forest", "kaleth", "kaleth_quests", "v025", "v0251", "v026", "v027", "v0271", "v0291", "net", "mob") } else { @("balance", "feature", "quest_cs") }
New-Item -ItemType Directory -Force $Out | Out-Null
$results = @()

function Start-Game([string[]]$gameArgs, [string]$log, [int]$w = 1280, [int]$h = 720) {
    $a = @("-screen-fullscreen", "0", "-screen-width", "$w", "-screen-height", "$h", "-logFile", "`"$log`"") + $gameArgs
    return Start-Process $Build -ArgumentList $a -PassThru
}

function Wait-Game($procs, [int]$seconds) {
    $deadline = (Get-Date).AddSeconds($seconds); $timedOut = $false
    foreach ($p in $procs) {
        $left = [int][Math]::Max(1, ($deadline - (Get-Date)).TotalMilliseconds)
        if (-not $p.WaitForExit($left)) { $p.Kill(); $timedOut = $true }
    }
    return $timedOut
}

function Get-Exceptions([string[]]$logs) {
    $ex = @()
    foreach ($l in $logs) { if (Test-Path $l) { $ex += Select-String -Path $l -Pattern "Exception" | Select-Object -First 3 | ForEach-Object { $_.Line.Trim() } } }
    return $ex
}

foreach ($t in $tests) {
    $dir = Join-Path $Out $t
    if (Test-Path $dir) { Remove-Item $dir -Recurse -Force }
    New-Item -ItemType Directory -Force $dir | Out-Null
    $log = Join-Path $Out "$t.log"
    $ok = $false; $lines = @(); $logs = @($log); $timedOut = $false
    Write-Host "== $t ..." -ForegroundColor Cyan
    switch ($t) {
        "balance" {
            $timedOut = Wait-Game @(Start-Game @("-balancetest", "`"$dir`"") $log) 60
            $txt = Get-Content "$dir\log.txt" -ErrorAction SilentlyContinue
            $ok = $txt -and ($txt | Select-String -Pattern "ALL BALANCE CHECKS PASSED" -Quiet)
            $lines = $txt
        }
        "feature" {
            $timedOut = Wait-Game @(Start-Game @("-featuretest", "`"$dir`"", "-lang", "cs") $log) 480
            $txt = Get-Content "$dir\log.txt" -ErrorAction SilentlyContinue
            $ok = $txt -and -not ($txt | Select-String -Pattern "FAIL|NOT OK" -Quiet)
            $lines = $txt | Select-String -Pattern "OK|FAIL" | Select-Object -First 12 | ForEach-Object { $_.Line }
        }
        { $_ -in "quest_cs", "quest_en" } {
            $lang = $t.Substring(6)
            $timedOut = Wait-Game @(Start-Game @("-questtest", "`"$dir`"", "-lang", $lang) $log) 400
            $txt = Get-Content "$dir\log.txt" -ErrorAction SilentlyContinue
            $ok = $txt -and ($txt | Select-String -Pattern "ALL QUEST CHECKS PASSED" -Quiet)
            $lines = $txt | Select-String -Pattern "FAIL|PASSED|Story finished" | Select-Object -First 6 | ForEach-Object { $_.Line }
        }
        "anim" {
            $timedOut = Wait-Game @(Start-Game @("-featuretest", "`"$dir`"", "-animtest", "-lang", "cs") $log) 420
            $txt = Get-Content "$dir\log.txt" -ErrorAction SilentlyContinue
            $ok = $txt -and -not ($txt | Select-String -Pattern "FAIL" -CaseSensitive -Quiet)
            $lines = $txt | Select-String -Pattern "FAIL|průniky" | Select-Object -First 8
        }
        "valley" {
            $timedOut = Wait-Game @(Start-Game @("-featuretest", "`"$dir`"", "-valleytest", "-lang", "cs") $log) 240
            $txt = Get-Content "$dir\log.txt" -ErrorAction SilentlyContinue
            $ok = $txt -and -not ($txt | Select-String -Pattern "FAIL" -CaseSensitive -Quiet)
            $lines = $txt | Select-Object -First 6
        }
        "kaleth" {
            $timedOut = Wait-Game @(Start-Game @("-featuretest", "`"$dir`"", "-kalethtest", "-lang", "cs") $log) 300
            $txt = Get-Content "$dir\log.txt" -ErrorAction SilentlyContinue
            $ok = $txt -and ($txt | Select-String -Pattern "Kaleth test done" -Quiet) -and -not ($txt | Select-String -Pattern "FAIL" -CaseSensitive -Quiet)
            $lines = $txt | Select-String -Pattern "FAIL|Fish caught|Copper|Boss|NPCs" | Select-Object -First 12 | ForEach-Object { $_.Line }
        }
        "kaleth_quests" {
            $timedOut = Wait-Game @(Start-Game @("-featuretest", "`"$dir`"", "-kalethquests", "-lang", "cs") $log) 300
            $txt = Get-Content "$dir\log.txt" -ErrorAction SilentlyContinue
            $ok = $txt -and ($txt | Select-String -Pattern "Kaleth quest test done" -Quiet) -and -not ($txt | Select-String -Pattern "FAIL" -CaseSensitive -Quiet)
            $lines = $txt | Select-String -Pattern "FAIL|skill lvl|Walked|Dry beach" | Select-Object -First 12 | ForEach-Object { $_.Line }
        }
        "v025" {
            $timedOut = Wait-Game @(Start-Game @("-featuretest", "`"$dir`"", "-v025test", "-lang", "cs") $log) 300
            $txt = Get-Content "$dir\log.txt" -ErrorAction SilentlyContinue
            $ok = $txt -and ($txt | Select-String -Pattern "v025 test done" -Quiet) -and -not ($txt | Select-String -Pattern "FAIL" -CaseSensitive -Quiet)
            $lines = $txt | Select-String -Pattern "FAIL|Weapon|Metin|Focus|life" | Select-Object -First 12 | ForEach-Object { $_.Line }
        }
        "v028" {
            # tři nezávislé části najednou (~1 min)
            $ps = @(); $logs = @()
            foreach ($part in "saves", "legend", "hard") { $l = Join-Path $Out "$t`_$part.log"; $logs += $l; $ps += Start-Game @("-featuretest", "`"$dir\$part`"", "-v028test", "-part", $part, "-lang", "cs") $l }
            $timedOut = Wait-Game $ps 200
            $txt = Get-Content "$dir\*\log.txt" -ErrorAction SilentlyContinue
            $ok = $txt -and @($txt | Select-String -Pattern "v028 test done").Count -eq 3 -and -not ($txt | Select-String -Pattern "FAIL" -CaseSensitive -Quiet)
            $lines = $txt | Select-String -Pattern "FAIL|save on main" | Select-Object -First 20 | ForEach-Object { $_.Line }
        }
        "v029" {
            # čtyři nezávislé části najednou
            $ps = @(); $logs = @()
            foreach ($part in "forest", "wake", "tree", "boss") { $l = Join-Path $Out "$t`_$part.log"; $logs += $l; $ps += Start-Game @("-featuretest", "`"$dir\$part`"", "-v029test", "-part", $part, "-lang", "cs") $l }
            $timedOut = Wait-Game $ps 240
            $txt = Get-Content "$dir\*\log.txt" -ErrorAction SilentlyContinue
            $ok = $txt -and @($txt | Select-String -Pattern "v029 test done").Count -eq 4 -and -not ($txt | Select-String -Pattern "FAIL" -CaseSensitive -Quiet)
            $lines = $txt | Select-String -Pattern "FAIL|build" | Select-Object -First 25 | ForEach-Object { $_.Line }
        }
        "mp_forest" {
            $l2 = Join-Path $Out "$t`_client.log"; $logs += $l2
            $timedOut = Wait-Game @((Start-Game @("-mpforesttest", "host", "`"$dir`"", "-lang", "cs") $log), (Start-Game @("-mpforesttest", "client", "`"$dir`"", "-lang", "cs") $l2)) 170
            $txt = Get-Content "$dir\log_*.txt" -ErrorAction SilentlyContinue
            $ok = $txt -and (Test-Path "$dir\log_host.txt") -and (Test-Path "$dir\log_client.txt") -and -not ($txt | Select-String -Pattern "FAIL" -CaseSensitive -Quiet)
            $lines = $txt | Select-String -Pattern "FAIL|done" | Select-Object -First 20 | ForEach-Object { $_.Line }
        }
        "mp_loot" {
            $l2 = Join-Path $Out "$t`_client.log"; $logs += $l2
            $timedOut = Wait-Game @((Start-Game @("-mploottest", "host", "`"$dir`"", "-lang", "cs") $log), (Start-Game @("-mploottest", "client", "`"$dir`"", "-lang", "cs") $l2)) 170
            $txt = Get-Content "$dir\log_*.txt" -ErrorAction SilentlyContinue
            $ok = $txt -and (Test-Path "$dir\log_host.txt") -and (Test-Path "$dir\log_client.txt") -and -not ($txt | Select-String -Pattern "FAIL" -CaseSensitive -Quiet)
            $lines = $txt | Select-String -Pattern "FAIL" | Select-Object -First 20 | ForEach-Object { $_.Line }
        }
        "v0291" {
            $timedOut = Wait-Game @(Start-Game @("-featuretest", "`"$dir`"", "-v0291test", "-lang", "cs") $log) 360
            $txt = Get-Content "$dir\log.txt" -ErrorAction SilentlyContinue
            $ok = $txt -and ($txt | Select-String -Pattern "v0291 test done" -Quiet) -and -not ($txt | Select-String -Pattern "FAIL" -CaseSensitive -Quiet)
            $lines = $txt | Select-String -Pattern "FAIL|walk|window|boss" | Select-Object -First 20 | ForEach-Object { $_.Line }
        }
        "v0271" {
            $timedOut = Wait-Game @(Start-Game @("-featuretest", "`"$dir`"", "-v0271test", "-lang", "cs") $log) 360
            $txt = Get-Content "$dir\log.txt" -ErrorAction SilentlyContinue
            $ok = $txt -and ($txt | Select-String -Pattern "v0271 test done" -Quiet) -and -not ($txt | Select-String -Pattern "FAIL" -CaseSensitive -Quiet)
            $lines = $txt | Select-String -Pattern "FAIL|Path|reached|Follow" | Select-Object -First 20 | ForEach-Object { $_.Line }
        }
        "v027" {
            $timedOut = Wait-Game @(Start-Game @("-featuretest", "`"$dir`"", "-v027test", "-lang", "cs") $log) 360
            $txt = Get-Content "$dir\log.txt" -ErrorAction SilentlyContinue
            $ok = $txt -and ($txt | Select-String -Pattern "v027 test done" -Quiet) -and -not ($txt | Select-String -Pattern "FAIL" -CaseSensitive -Quiet)
            $lines = $txt | Select-String -Pattern "FAIL|WindowCache|FX pool|Path|Coins|Food" | Select-Object -First 20 | ForEach-Object { $_.Line }
        }
        "v026" {
            $timedOut = Wait-Game @(Start-Game @("-featuretest", "`"$dir`"", "-v026test", "-lang", "cs") $log) 300
            $txt = Get-Content "$dir\log.txt" -ErrorAction SilentlyContinue
            $ok = $txt -and ($txt | Select-String -Pattern "v026 test done" -Quiet) -and -not ($txt | Select-String -Pattern "FAIL" -CaseSensitive -Quiet)
            $lines = $txt | Select-String -Pattern "FAIL|Sky|Death|Nav|Gem|Better" | Select-Object -First 20 | ForEach-Object { $_.Line }
        }
        "v0251" {
            $timedOut = Wait-Game @(Start-Game @("-featuretest", "`"$dir`"", "-v0251test", "-lang", "cs") $log) 300
            $txt = Get-Content "$dir\log.txt" -ErrorAction SilentlyContinue
            $ok = $txt -and ($txt | Select-String -Pattern "v0251 test done" -Quiet) -and -not ($txt | Select-String -Pattern "FAIL" -CaseSensitive -Quiet)
            $lines = $txt | Select-String -Pattern "FAIL|Cues" | Select-Object -First 12 | ForEach-Object { $_.Line }
        }
        "temple" {
            $timedOut = Wait-Game @(Start-Game @("-featuretest", "`"$dir`"", "-templetest", "-lang", "cs") $log) 240
            $txt = Get-Content "$dir\log.txt" -ErrorAction SilentlyContinue
            $ok = $txt -and ($txt | Select-String -Pattern "ALL TEMPLE CHECKS PASSED" -Quiet)
            $lines = $txt | Select-String -Pattern "FAIL|PASSED|Chest|Phase" | Select-Object -First 10 | ForEach-Object { $_.Line }
        }
        "look" {
            $timedOut = Wait-Game @(Start-Game @("-featuretest", "`"$dir`"", "-looktest", "-lang", "cs") $log) 180
            $txt = Get-Content "$dir\log.txt" -ErrorAction SilentlyContinue
            $ok = [bool]$txt -and (Get-ChildItem $dir -Filter *.png).Count -ge 5
            $lines = @($txt) + ("snímků: " + (Get-ChildItem $dir -Filter *.png).Count)
        }
        "mob" {
            $extra = @(); if ($Mobs) { $extra = @("-mobs", $Mobs) }
            $timedOut = Wait-Game @(Start-Game (@("-featuretest", "`"$dir`"", "-mobtest", "-lang", "cs") + $extra) $log) 400
            $txt = Get-Content "$dir\log.txt" -ErrorAction SilentlyContinue
            $ok = [bool]($txt -match "MOBTEST OK")
            $lines = @($txt | Select-Object -Last 3) + ("listů: " + (Get-ChildItem $dir -Filter mobs_*.png).Count)
        }
        "perf" {
            $timedOut = Wait-Game @(Start-Game @("-perftest", "`"$dir`"", "-lang", "cs") $log) 240
            $txt = Get-Content "$dir\log.txt" -ErrorAction SilentlyContinue
            $ok = $txt -and ($txt | Select-String -Pattern "MEAN" -Quiet) -and -not ($txt | Select-String -Pattern "FAIL" -CaseSensitive -Quiet)
            $lines = $txt | Select-String -Pattern "Startup|MEAN|UI ms|QUALITY|LAZY|REFLECT|BACKGROUND|Instancing" | ForEach-Object { $_.Line }
        }
        "perf_noopt" {
            # v0.15.0: stejný perf test s vypnutými novými optimalizacemi (srovnání ve stejném buildu)
            $timedOut = Wait-Game @(Start-Game @("-perftest", "`"$dir`"", "-lang", "cs", "-noopt") $log) 240
            $txt = Get-Content "$dir\log.txt" -ErrorAction SilentlyContinue
            $ok = $txt -and ($txt | Select-String -Pattern "MEAN" -Quiet)
            $lines = $txt | Select-String -Pattern "Startup|MEAN|UI ms|QUALITY" | ForEach-Object { $_.Line }
        }
        "mp" {
            $logC = Join-Path $Out "mp_client.log"; $logs += $logC
            $h = Start-Game @("-mptest", "host", "`"$dir`"") $log 800 450
            Start-Sleep -Seconds 8
            $c = Start-Game @("-mptest", "client", "`"$dir`"") $logC 800 450
            $timedOut = Wait-Game @($h, $c) 300
            $hl = Get-Content "$dir\host_log.txt" -ErrorAction SilentlyContinue
            $cl = Get-Content "$dir\client_log.txt" -ErrorAction SilentlyContinue
            $ok = $hl -and $cl -and -not ($cl | Select-String -Pattern "odpojen|FAIL" -Quiet)
            $lines = @($hl | Select-Object -Last 3) + @($cl | Select-Object -Last 3)
        }
        "mp_temple" {
            $logC = Join-Path $Out "mp_temple_client.log"; $logs += $logC
            $h = Start-Game @("-mptempletest", "host", "`"$dir`"") $log 800 450
            Start-Sleep -Seconds 8
            $c = Start-Game @("-mptempletest", "client", "`"$dir`"") $logC 800 450
            $timedOut = Wait-Game @($h, $c) 240
            $hl = Get-Content "$dir\temple_host_log.txt" -ErrorAction SilentlyContinue
            $cl = Get-Content "$dir\temple_client_log.txt" -ErrorAction SilentlyContinue
            $ok = $hl -and $cl -and -not (@($hl) + @($cl) | Select-String -Pattern "FAIL" -CaseSensitive -Quiet)
            $lines = @($hl | Select-String -Pattern "FAIL|chest|mul|done" | ForEach-Object { $_.Line }) + @($cl | Select-String -Pattern "FAIL|chest|done" | ForEach-Object { $_.Line })
        }
        "pvp" {
            $logC = Join-Path $Out "pvp_client.log"; $logs += $logC
            $h = Start-Game @("-pvptest", "host", "`"$dir`"") $log 800 450
            Start-Sleep -Seconds 8
            $c = Start-Game @("-pvptest", "client", "`"$dir`"") $logC 800 450
            $timedOut = Wait-Game @($h, $c) 300
            $hl = Get-Content "$dir\pvp_host_log.txt" -ErrorAction SilentlyContinue
            $cl = Get-Content "$dir\pvp_client_log.txt" -ErrorAction SilentlyContinue
            $ok = $hl -and $cl -and -not (@($hl) + @($cl) | Select-String -Pattern "FAIL" -CaseSensitive -Quiet)
            $lines = @($hl | Select-Object -Last 3) + @($cl | Select-Object -Last 3)
        }
        "net" {
            # hra přes internet: lokální relay (FastAPI) + host a klient s kódem místnosti; výpadek, návrat, podvody
            $logC = Join-Path $Out "net_client.log"; $logs += $logC
            $relay = Start-Process python -ArgumentList "`"$PSScriptRoot\relay\relay.py`"" -PassThru -WindowStyle Hidden
            Start-Sleep -Seconds 3
            $h = Start-Game @("-nettest", "host", "`"$dir`"", "ws://127.0.0.1:8765") $log 800 450
            Start-Sleep -Seconds 8
            $c = Start-Game @("-nettest", "client", "`"$dir`"", "ws://127.0.0.1:8765") $logC 800 450
            $timedOut = Wait-Game @($h, $c) 240
            if (-not $relay.HasExited) { $relay.Kill() }
            $hl = Get-Content "$dir\net_host_log.txt" -ErrorAction SilentlyContinue
            $cl = Get-Content "$dir\net_client_log.txt" -ErrorAction SilentlyContinue
            $ok = $hl -and $cl -and -not (@($hl) + @($cl) | Select-String -Pattern "FAIL" -CaseSensitive -Quiet)
            $lines = @($hl) + @($cl)
        }
        "trade" {
            $logC = Join-Path $Out "trade_client.log"; $logs += $logC
            $h = Start-Game @("-tradetest", "host", "`"$dir`"") $log 800 450
            Start-Sleep -Seconds 8
            $c = Start-Game @("-tradetest", "client", "`"$dir`"") $logC 800 450
            $timedOut = Wait-Game @($h, $c) 200
            $hl = Get-Content "$dir\trade_host_log.txt" -ErrorAction SilentlyContinue
            $cl = Get-Content "$dir\trade_client_log.txt" -ErrorAction SilentlyContinue
            $ok = $hl -and $cl -and -not (@($hl) + @($cl) | Select-String -Pattern "FAIL" -CaseSensitive -Quiet)
            $lines = @($hl) + @($cl)
        }
        default { Write-Host "Neznámý test: $t" -ForegroundColor Yellow; continue }
    }
    $ex = Get-Exceptions $logs
    if ($ex.Count -gt 0 -or $timedOut) { $ok = $false }
    $results += [pscustomobject]@{ Test = $t; Result = $(if ($ok) { "OK" } else { "FAIL" }); Note = $(if ($timedOut) { "časový limit" } elseif ($ex.Count) { "výjimky: $($ex.Count)" } else { "" }) }
    $lines | ForEach-Object { Write-Host "   $_" }
    $ex | ForEach-Object { Write-Host "   ! $_" -ForegroundColor Red }
}

Write-Host "`n===== SOUHRN =====" -ForegroundColor Cyan
$results | Format-Table -AutoSize | Out-String | Write-Host
Write-Host "Logy a snímky: $Out"
if ($results | Where-Object { $_.Result -ne "OK" }) { exit 1 } else { exit 0 }
