# Agent 07 - Downloads intake runner (Windows Task Scheduler, every 15 min).
# ASCII only: Windows PowerShell 5.1 reads BOM-less files as ANSI.
param([switch]$DryRun, [switch]$All, [switch]$NoSim)
$ErrorActionPreference = 'Continue'
$here  = Split-Path -Parent $MyInvocation.MyCommand.Path
$repo  = Split-Path -Parent (Split-Path -Parent $here)
$state = Join-Path $env:LOCALAPPDATA 'CMBIOPHARM\downloads-intake'
New-Item -ItemType Directory -Force $state | Out-Null
$log   = Join-Path $state ('intake-' + (Get-Date -Format 'yyyy-MM') + '.log')
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)

$mutex = New-Object System.Threading.Mutex($false, 'Global\CMB-downloads-intake')
if (-not $mutex.WaitOne(0)) { exit 0 }
try {
    function Write-Log([string]$m) {
        $line = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss') + ' ' + $m
        [System.IO.File]::AppendAllText($log, $line + "`r`n", (New-Object System.Text.UTF8Encoding($false)))
    }
    # base clone is pull-only: fast-forward when clean, never commit here
    if (-not (git -C $repo status --porcelain)) { git -C $repo pull --ff-only --quiet 2>$null | Out-Null }

    $pyArgs = @((Join-Path $here 'intake.py'))
    if ($DryRun) { $pyArgs += '--dry-run' }
    if ($All)    { $pyArgs += '--all' }
    $out = & python @pyArgs 2>&1 | Out-String
    Write-Log ("intake exit=$LASTEXITCODE`r`n" + $out.TrimEnd())

    $pending = Join-Path $state 'sim_pending.json'
    if (-not $DryRun -and -not $NoSim -and (Test-Path $pending)) {
        $rules = Get-Content (Join-Path $here 'rules.json') -Raw -Encoding UTF8 | ConvertFrom-Json
        $hook  = $rules.sim_hook
        $last  = Join-Path $state 'sim_last_run.txt'
        $due   = $true
        if (Test-Path $last) {
            $due = ((Get-Date) - (Get-Item $last).LastWriteTime).TotalMinutes -ge $hook.min_interval_minutes
        }
        if ($hook.enabled -and $due) {
            $rnd  = $hook.rnd_repo -replace '^~', $env:USERPROFILE
            $bash = 'C:\Program Files\Git\bin\bash.exe'
            Set-Content $last (Get-Date -Format o) -Encoding ascii
            $simOut = & $bash (Join-Path $here 'sim_refresh.sh') $rnd $hook.mode $state 2>&1 | Out-String
            $code = $LASTEXITCODE
            Write-Log ("sim_refresh mode=$($hook.mode) exit=$code`r`n" + $simOut.TrimEnd())
            # exit 0 = done, 2 = gate blocked (needs a person). Either way the request was handled.
            if ($code -eq 0 -or $code -eq 2) { Remove-Item $pending -Force }
        }
    }
} finally {
    $mutex.ReleaseMutex()
}
