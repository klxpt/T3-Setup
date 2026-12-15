#Requires -Version 5.1
<#
.SYNOPSIS
    Register Windows Task Scheduler watchdog tasks under \T3-Setup\.
.DESCRIPTION
    Idempotently registers repeating time-triggered tasks for mem-watchdog,
    t3-tmp-clean, and optionally agent-usage-watchdog.
    The watchdog tasks use NO AtStartup or AtLogon triggers and NO StartWhenAvailable setting;
    they pass --if-t3-running so they exit 0 immediately when T3 Code is not running.
    The one exception (owner, 2026-12-15): \T3-Setup\teamclaude starts the TeamClaude proxy
    (127.0.0.1:3456) at logon, when teamclaude is installed and -IncludeTeamClaude is passed.
#>
[CmdletBinding()]
param(
    [switch]$IncludeT3Watchdog,
    [switch]$IncludeTeamClaude,
    [string]$BinDir = (Join-Path $env:USERPROFILE ".local\bin")
)

$ErrorActionPreference = 'Stop'

$taskFolder = '\T3-Setup\'
$userId = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name

function Register-WatchdogTask {
    param(
        [string]$TaskName,
        [string]$CommandPath,
        [string]$Arguments,
        [TimeSpan]$Interval,
        [string]$Description
    )

    if (-not (Test-Path -LiteralPath $CommandPath)) {
        throw "Watchdog command not found: $CommandPath"
    }

    # pythonw.exe has no console, so the task never flashes a window.
    $action = New-ScheduledTaskAction -Execute $pythonw -Argument "`"$CommandPath`" $Arguments" -WorkingDirectory $env:USERPROFILE
    $trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval $Interval
    $settings = New-ScheduledTaskSettingsSet `
        -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries `
        -MultipleInstances IgnoreNew `
        -ExecutionTimeLimit (New-TimeSpan -Minutes 5)
    $principal = New-ScheduledTaskPrincipal -UserId $userId -LogonType Interactive -RunLevel Limited

    Register-ScheduledTask `
        -TaskPath $taskFolder `
        -TaskName $TaskName `
        -Action $action `
        -Trigger $trigger `
        -Settings $settings `
        -Principal $principal `
        -Description $Description `
        -Force | Out-Null

    Write-Host "  Registered $taskFolder$TaskName (every $($Interval.TotalMinutes) min, --if-t3-running)"
}

$memCmd = Join-Path $BinDir 'mem-watchdog'
$usageCmd = Join-Path $BinDir 'agent-usage'

$pythonw = $null
$exe = $null
# PS 5.1 turns any native stderr under 2>$null into a terminating error with Stop, so catch it.
if (Get-Command py -ErrorAction SilentlyContinue) { try { $exe = & py -3 -c 'import sys;print(sys.executable)' 2>$null | Select-Object -First 1 } catch { $exe = $null } }
if (-not $exe -and (Get-Command python -ErrorAction SilentlyContinue)) { try { $exe = & python -c 'import sys;print(sys.executable)' 2>$null | Select-Object -First 1 } catch { $exe = $null } }
if ($exe) {
    $candidate = Join-Path (Split-Path -Parent $exe) 'pythonw.exe'
    if (Test-Path -LiteralPath $candidate) { $pythonw = $candidate }
}
if (-not $pythonw) { throw 'pythonw.exe not found next to the Python interpreter' }

Register-WatchdogTask `
    -TaskName 'mem-watchdog' `
    -CommandPath $memCmd `
    -Arguments '--if-t3-running' `
    -Interval (New-TimeSpan -Minutes 1) `
    -Description 'Watch memory and temp usage when T3 Code is running'

Register-WatchdogTask `
    -TaskName 't3-tmp-clean' `
    -CommandPath $memCmd `
    -Arguments '--clean-tmp --if-t3-running' `
    -Interval (New-TimeSpan -Hours 1) `
    -Description 'Clean old agent temp files hourly when T3 Code is running'

if ($IncludeT3Watchdog) {
    Register-WatchdogTask `
        -TaskName 'agent-usage-watchdog' `
        -CommandPath $usageCmd `
        -Arguments '--watchdog --if-t3-running' `
        -Interval (New-TimeSpan -Minutes 2) `
        -Description 'Switch T3 Code threads stopped on a usage limit when T3 Code is running'
}

if ($IncludeTeamClaude) {
    $tc = (Get-Command teamclaude -ErrorAction SilentlyContinue).Source
    if (-not $tc) { throw 'teamclaude not found on PATH' }
    # Logon, not a repeating task: the proxy stays up; IgnoreNew keeps a second copy from starting.
    $action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -WindowStyle Hidden -Command `"& '$tc' server --headless`""
    $trigger = New-ScheduledTaskTrigger -AtLogOn -User $userId
    $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero)
    $principal = New-ScheduledTaskPrincipal -UserId $userId -LogonType Interactive -RunLevel Limited
    Register-ScheduledTask -TaskPath $taskFolder -TaskName 'teamclaude' -Action $action -Trigger $trigger -Settings $settings -Principal $principal `
        -Description 'Start the TeamClaude proxy (127.0.0.1:3456) at logon' -Force | Out-Null
    Write-Host "  Registered ${taskFolder}teamclaude (at logon)"
}

