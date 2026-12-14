#Requires -Version 5.1
<#
.SYNOPSIS
    Register Windows Task Scheduler watchdog tasks under \T3-Setup\.
.DESCRIPTION
    Idempotently registers repeating time-triggered tasks for mem-watchdog,
    t3-tmp-clean, and optionally agent-usage-watchdog.
    Uses NO AtStartup or AtLogon triggers and NO StartWhenAvailable setting;
    all tasks pass --if-t3-running so they exit 0 immediately when T3 Code is not running.
#>
[CmdletBinding()]
param(
    [switch]$IncludeT3Watchdog,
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

    $action = New-ScheduledTaskAction -Execute $CommandPath -Argument $Arguments -WorkingDirectory $env:USERPROFILE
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

$memCmd = Join-Path $BinDir 'mem-watchdog.cmd'
$usageCmd = Join-Path $BinDir 'agent-usage.cmd'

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
