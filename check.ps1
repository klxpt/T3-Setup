#Requires -Version 5.1
<#
.SYNOPSIS
    Verify installed T3-Setup components on Windows.
.DESCRIPTION
    Mirrors check.sh for Windows PowerShell 5.1+.
    Prints PASS/FAIL/SKIP summary and exits with the number of failed checks.
#>
[CmdletBinding()]
param()

$ErrorActionPreference = 'Continue'

# Bypass the teamclaude alias from $PROFILE: it refuses to run while the proxy is down.
$script:RealClaude = Get-Command claude -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if ($script:RealClaude) { function claude { & $script:RealClaude.Source @args } }

$Here = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Definition }
$HomeDir = $env:USERPROFILE
$BinDir = Join-Path $HomeDir '.local\bin'
$CfgDir = if ($env:XDG_CONFIG_HOME) { $env:XDG_CONFIG_HOME } else { Join-Path $HomeDir '.config' }
$CodexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HomeDir '.codex' }
$T3Home = if ($env:T3CODE_HOME) { $env:T3CODE_HOME } else { Join-Path $HomeDir '.t3' }
$T3SettingsPath = Join-Path (Join-Path $T3Home 'userdata') 'settings.json'

foreach ($d in @($BinDir, (Join-Path $HomeDir '.opencode\bin'), (Join-Path $env:APPDATA 'npm'))) {
    if ((Test-Path -LiteralPath $d) -and ($env:PATH -notlike "*$d*")) {
        $env:PATH = "$d;$env:PATH"
    }
}

$script:Fails = 0

function Write-Pass {
    param([string]$Message)
    Write-Host '  ' -NoNewline
    Write-Host 'PASS' -ForegroundColor Green -NoNewline
    Write-Host " $Message"
}

function Write-Fail {
    param([string]$Message)
    Write-Host '  ' -NoNewline
    Write-Host 'FAIL' -ForegroundColor Red -NoNewline
    Write-Host " $Message"
    $script:Fails++
}

function Write-Skip {
    param([string]$Message)
    Write-Host "  SKIP $Message"
}

function Invoke-Check {
    param(
        [string]$Name,
        [scriptblock]$Test
    )
    $ok = $false
    try {
        $result = & $Test 2>$null
        if ($result -is [bool]) {
            $ok = $result
        }
        else {
            $ok = ($LASTEXITCODE -eq 0)
        }
    }
    catch {
        $ok = $false
    }
    if ($ok) {
        Write-Pass $Name
    }
    else {
        Write-Fail $Name
    }
}

function Test-Command {
    param([string]$Name)
    return [bool](Get-Command $Name -ErrorAction SilentlyContinue)
}

$RecordPath = Join-Path (Join-Path $CfgDir 't3-setup') 'components'
$RecordedComponents = @()
if (Test-Path -LiteralPath $RecordPath) {
    $RecordedComponents = Get-Content -LiteralPath $RecordPath | ForEach-Object { $_.Trim() } | Where-Object { $_ -ne '' }
}

function Test-Recorded {
    param([string]$Name)
    return ($RecordedComponents -contains $Name)
}

function Test-Installed {
    param(
        [string]$Name,
        [string]$BinName
    )
    if (-not $BinName) { $BinName = $Name }
    return ((Test-Recorded $Name) -or (Test-Command $BinName))
}

function Test-Integration {
    param([string]$Name)
    if (-not (Test-Path -LiteralPath $RecordPath)) {
        return $true
    }
    return (Test-Recorded $Name)
}

function Expand-HomePath {
    param([string]$PathValue)
    if ($PathValue -match '^~[/\\](.*)$') {
        return Join-Path $HomeDir ($Matches[1] -replace '/', '\')
    }
    return $PathValue
}

function Test-JsonFile {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return $false }
    try {
        $null = Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json
        return $true
    }
    catch {
        return $false
    }
}

function Get-T3Setting {
    param([string]$FieldPath)
    if (-not (Test-Path -LiteralPath $T3SettingsPath)) { return $false }
    try {
        $obj = Get-Content -LiteralPath $T3SettingsPath -Raw | ConvertFrom-Json
        $cur = $obj
        foreach ($field in ($FieldPath -split '\.')) {
            if ($null -eq $cur) { return $false }
            $prop = $cur.PSObject.Properties[$field]
            if ($null -eq $prop) { return $false }
            $cur = $prop.Value
        }
        if ($null -eq $cur) { return $false }
        if ($cur -is [System.Management.Automation.PSCustomObject]) {
            $enabledProp = $cur.PSObject.Properties['enabled']
            if ($null -ne $enabledProp) {
                return [bool]$enabledProp.Value
            }
            return $true
        }
        return [bool]$cur
    }
    catch {
        return $false
    }
}

function Test-T3BinaryPath {
    param([string]$Instance)
    if (-not (Test-Path -LiteralPath $T3SettingsPath)) { return $true }
    try {
        $obj = Get-Content -LiteralPath $T3SettingsPath -Raw | ConvertFrom-Json
        $instancesProp = $obj.PSObject.Properties['providerInstances']
        if ($null -eq $instancesProp -or $null -eq $instancesProp.Value) { return $true }
        $instanceProp = $instancesProp.Value.PSObject.Properties[$Instance]
        if ($null -eq $instanceProp -or $null -eq $instanceProp.Value) { return $true }
        $configProp = $instanceProp.Value.PSObject.Properties['config']
        if ($null -eq $configProp -or $null -eq $configProp.Value) { return $true }
        $binaryProp = $configProp.Value.PSObject.Properties['binaryPath']
        if ($null -eq $binaryProp) { return $true }
        return ($binaryProp.Value -is [string]) -and (-not [string]::IsNullOrWhiteSpace($binaryProp.Value))
    }
    catch {
        return $false
    }
}

function Test-ActiveProvider {
    param(
        [string]$ConfPath,
        [string]$ProviderName
    )
    if (-not (Test-Path -LiteralPath $ConfPath)) { return $false }
    try {
        $cfg = Get-Content -LiteralPath $ConfPath -Raw | ConvertFrom-Json
        foreach ($p in $cfg.providers) {
            if ($p.name -eq $ProviderName) {
                $enabledProp = $p.PSObject.Properties['enabled']
                if ($null -eq $enabledProp -or [bool]$enabledProp.Value) {
                    return $true
                }
            }
        }
        return $false
    }
    catch {
        return $false
    }
}

function Test-ScheduledWatchdogTask {
    param([string]$TaskName)
    try {
        $task = Get-ScheduledTask -TaskPath '\T3-Setup\' -TaskName $TaskName -ErrorAction Stop
        if (-not $task.Settings.Enabled) { return $false }
        if ($task.State -notin @('Ready', 'Running')) { return $false }
        foreach ($trig in $task.Triggers) {
            $cimName = $trig.CimClass.CimClassName
            if ($cimName -in @('MSFT_TaskBootTrigger', 'MSFT_TaskLogonTrigger')) {
                return $false
            }
        }
        return $true
    }
    catch {
        return $false
    }
}

# Locate Python 3 for setup.py probe
$PythonExe = $null
$PythonPrefixArgs = @()
if (Test-Command 'python') {
    $pyVer = & python --version 2>&1
    if ($LASTEXITCODE -eq 0 -and "$pyVer" -match 'Python 3\.') { $PythonExe = 'python' }
}
if (-not $PythonExe -and (Test-Command 'py')) {
    $pyVer = & py -3 --version 2>&1
    if ($LASTEXITCODE -eq 0 -and "$pyVer" -match 'Python 3\.') {
        $PythonExe = 'py'
        $PythonPrefixArgs = @('-3')
    }
}

Write-Host 'Tools'
foreach ($c in @('t3code', 'codex', 'antigravity', 'opencode', 'grok', 'teamclaude', 'serena', 'agent-usage')) {
    switch ($c) {
        't3code'      { $bin = 't3' }
        'antigravity' { $bin = 'agy' }
        'serena'      { $bin = 'uvx' }
        default       { $bin = $c }
    }
    if (Test-Installed $c $bin) {
        Invoke-Check "$bin installed" { Test-Command $bin }
    }
    else {
        Write-Skip $c
    }
}

$hasUsage = $false
if (Test-Installed 'agent-usage' 'agent-usage') {
    $hasUsage = $true
    $ConfPath = if ($env:AGENT_USAGE_CONFIG) { $env:AGENT_USAGE_CONFIG } else { Join-Path (Join-Path $CfgDir 'agent-usage') 'providers.json' }
    Write-Host 'agent-usage'
    Invoke-Check 'self-test' { & agent-usage --self-test | Out-Null; $LASTEXITCODE -eq 0 }
    Invoke-Check 'workflow stats installed' { & agent-workflow-stats --help | Out-Null; $LASTEXITCODE -eq 0 }

    $rulesList = New-Object System.Collections.Generic.List[string]
    $enabledCount = 0
    if (Test-JsonFile $ConfPath) {
        Write-Pass 'provider config readable'
        $provCfg = Get-Content -LiteralPath $ConfPath -Raw | ConvertFrom-Json
        foreach ($p in $provCfg.providers) {
            $enabledProp = $p.PSObject.Properties['enabled']
            $isEnabled = ($null -eq $enabledProp) -or [bool]$enabledProp.Value
            if ($isEnabled) {
                $enabledCount++
                $rulesProp = $p.PSObject.Properties['rules']
                if ($null -ne $rulesProp -and $null -ne $rulesProp.Value) {
                    foreach ($r in $rulesProp.Value) {
                        if ($r) { $rulesList.Add((Expand-HomePath $r)) }
                    }
                }
            }
        }
        foreach ($ruleFile in $rulesList) {
            Invoke-Check $ruleFile {
                (Test-Path -LiteralPath $ruleFile) -and
                ((Get-Content -LiteralPath $ruleFile -Raw) -match 'agent-usage --check')
            }
        }
    }
    else {
        Write-Fail 'provider config readable'
    }

    foreach ($me in @('claude', 'codex')) {
        if ($enabledCount -lt 2 -or -not (Test-ActiveProvider $ConfPath $me)) { continue }
        $payload = "{`"session_id`":`"check-$PID`",`"hook_event_name`":`"PostToolUse`"}"
        $prevForce = $env:AGENT_USAGE_FORCE
        try {
            $env:AGENT_USAGE_FORCE = $me
            $hookOut = ($payload | & agent-usage --hook $me 2>$null) -join "`n"
        }
        finally {
            if ($null -eq $prevForce) {
                Remove-Item Env:\AGENT_USAGE_FORCE -ErrorAction SilentlyContinue
            }
            else {
                $env:AGENT_USAGE_FORCE = $prevForce
            }
        }
        $cacheWarned = Join-Path (Join-Path (Join-Path $HomeDir '.cache') 'agent-usage') "warned-$me-check-$PID"
        Remove-Item -LiteralPath $cacheWarned -Force -ErrorAction SilentlyContinue
        Invoke-Check "$me hook warns" { $hookOut -match 'HANDOFF' }
    }

    $usageOut = & agent-usage 2>$null
    if ($usageOut) {
        foreach ($line in $usageOut) {
            Write-Host "    $line"
        }
    }
}

foreach ($dir in @('.claude', '.claude-max', '.claude-pro')) {
    $part = $dir.TrimStart('.')
    if ($part -eq 'claude') { $part = 'claude-default' }
    $settingsPath = Join-Path (Join-Path $HomeDir $dir) 'settings.json'
    if (-not (Test-Recorded $part) -and -not (Test-Path -LiteralPath $settingsPath)) { continue }

    Invoke-Check "~/$dir Claude CLI" { Test-Command 'claude' }
    Invoke-Check "~/$dir settings" { Test-JsonFile $settingsPath }

    if (Test-Integration "explore-$dir") {
        Invoke-Check "~/$dir Opus advisor" {
            (Test-Path -LiteralPath $settingsPath) -and
            ((Get-Content -LiteralPath $settingsPath -Raw) -match '"advisorModel"\s*:\s*"opus"')
        }
        $exploreMd = Join-Path (Join-Path (Join-Path $HomeDir $dir) 'agents') 'Explore.md'
        Invoke-Check "~/$dir Explore on Haiku" {
            (Test-Path -LiteralPath $exploreMd) -and
            ((Get-Content -LiteralPath $exploreMd -Raw) -match '(?m)^model:\s*haiku')
        }
    }

    if ($part -ne 'claude-default') {
        if ($hasUsage -and (Test-Integration "hook-$dir")) {
            Invoke-Check "~/$dir handoff hook" {
                (Test-Path -LiteralPath $settingsPath) -and
                ((Get-Content -LiteralPath $settingsPath -Raw) -match 'agent-usage(\.cmd)?[\\"]*\s+--hook claude')
            }
        }
        if ((Test-Installed 'teamclaude' 'teamclaude') -and (Test-Integration "proxy-$dir")) {
            Invoke-Check "~/$dir proxy setting" {
                (Test-Path -LiteralPath $settingsPath) -and
                ((Get-Content -LiteralPath $settingsPath -Raw) -match 'ANTHROPIC_BASE_URL')
            }
        }
    }

    if (Test-Integration "ponytail-$part") {
        $prevClaudeCfg = $env:CLAUDE_CONFIG_DIR
        $pluginCount = 0
        try {
            $env:CLAUDE_CONFIG_DIR = Join-Path $HomeDir $dir
            $list = (& claude plugin list 2>$null) -join "`n"
            $pluginCount = ([regex]::Matches($list, 'ponytail@')).Count
        }
        finally {
            if ($null -eq $prevClaudeCfg) {
                Remove-Item Env:\CLAUDE_CONFIG_DIR -ErrorAction SilentlyContinue
            }
            else {
                $env:CLAUDE_CONFIG_DIR = $prevClaudeCfg
            }
        }
        Invoke-Check "~/$dir Ponytail installed once" { $pluginCount -eq 1 }
        if ($part -eq 'claude-max') {
            if (Test-Command 'bash') {
                Invoke-Check "~/$dir status line setting" {
                    (Test-Path -LiteralPath $settingsPath) -and
                    ((Get-Content -LiteralPath $settingsPath -Raw) -match 'ponytail-statusline\.sh')
                }
            }
            else { Write-Skip "~/$dir status line (needs bash)" }
            $slScript = Join-Path (Join-Path $HomeDir $dir) 'ponytail-statusline.sh'
            Invoke-Check "~/$dir status line script" { Test-Path -LiteralPath $slScript }
        }
    }
}

if (Test-Installed 'codex' 'codex') {
    $setupScript = Join-Path (Join-Path $Here 'config') 'setup.py'
    Invoke-Check 'Codex model, effort and speed configured' {
        if (-not $PythonExe) { return $false }
        $allArgs = @($PythonPrefixArgs) + @('-I', $setupScript, 'codex-defaults', 'probe')
        & $PythonExe @allArgs | Out-Null
        $LASTEXITCODE -eq 0
    }
    if ($hasUsage -and (Test-Integration 'hook-codex')) {
        $hooksJson = Join-Path $CodexHome 'hooks.json'
        Invoke-Check 'Codex handoff hook' {
            (Test-Path -LiteralPath $hooksJson) -and
            ((Get-Content -LiteralPath $hooksJson -Raw) -match 'agent-usage(\.cmd)?[\\"]*\s+--hook codex')
        }
        $codexToml = Join-Path $CodexHome 'config.toml'
        $hookTrustDir = Join-Path $CodexHome '.hook-trust'
        $hasHookTrust = ((Test-Path -LiteralPath $codexToml) -and ((Get-Content -LiteralPath $codexToml -Raw) -match 'hooks\.json:post_tool_use')) -or (Test-Path -LiteralPath $hookTrustDir)
        if ($hasHookTrust) {
            Write-Pass 'Codex hook trust store exists'
        }
        else {
            Write-Fail 'Codex hook trust (open codex, /hooks, trust the agent-usage hook)'
        }
    }
    if (Test-Integration 'ponytail-codex') {
        Invoke-Check 'Ponytail in Codex' {
            $out = (& codex plugin list 2>$null) -join "`n"
            $out -match 'ponytail@ponytail'
        }
    }
    $codexTomlPath = Join-Path $CodexHome 'config.toml'
    Invoke-Check 'superpowers off in Codex' {
        (Test-Path -LiteralPath $codexTomlPath) -and
        ((Get-Content -LiteralPath $codexTomlPath -Raw) -match [regex]::Escape('[plugins."superpowers@openai-curated-remote"]'))
    }
}

if ((Test-Installed 'antigravity' 'agy') -and (Test-Integration 'ponytail-antigravity')) {
    Invoke-Check 'Ponytail in Antigravity' {
        Push-Location $HomeDir
        try {
            $out = (& agy plugin list 2>$null) -join "`n"
            $out -match 'ponytail \(enabled'
        }
        finally {
            Pop-Location
        }
    }
}

if ($hasUsage -and (Test-Installed 't3code' 't3')) {
    Invoke-Check 'Task \T3-Setup\agent-usage-watchdog (no startup/logon trigger)' {
        Test-ScheduledWatchdogTask 'agent-usage-watchdog'
    }
}
if ($hasUsage) {
    Invoke-Check 'memory watchdog installed' { Test-Path -LiteralPath (Join-Path $BinDir 'mem-watchdog.cmd') }
    Invoke-Check 'Task \T3-Setup\t3-tmp-clean (no startup/logon trigger)' {
        Test-ScheduledWatchdogTask 't3-tmp-clean'
    }
    Invoke-Check 'Task \T3-Setup\mem-watchdog (no startup/logon trigger)' {
        Test-ScheduledWatchdogTask 'mem-watchdog'
    }
}

if (Test-Installed 'opencode' 'opencode') {
    Invoke-Check 'OpenCode 2.0.18 or later (T3 Code needs it)' {
        $verText = (& opencode --version 2>$null) -join ' '
        if ($verText -match '(\d+\.\d+\.\d+)') {
            return ([version]$Matches[1] -ge [version]'2.0.18')
        }
        return $false
    }
    if (Test-Integration 'ponytail-opencode') {
        $ocJson = Join-Path (Join-Path $CfgDir 'opencode') 'opencode.json'
        $ocJsonc = Join-Path (Join-Path $CfgDir 'opencode') 'opencode.jsonc'
        Invoke-Check 'Ponytail in OpenCode' {
            ((Test-Path -LiteralPath $ocJson) -and ((Get-Content -LiteralPath $ocJson -Raw) -match '@dietrichgebert/ponytail')) -or
            ((Test-Path -LiteralPath $ocJsonc) -and ((Get-Content -LiteralPath $ocJsonc -Raw) -match '@dietrichgebert/ponytail'))
        }
    }
}

if (Test-Installed 'teamclaude' 'teamclaude') {
    if ($PROFILE -and (Test-Path -LiteralPath $PROFILE)) {
        Invoke-Check 'claude alias through teamclaude in $PROFILE' {
            (Get-Content -LiteralPath $PROFILE -Raw) -match 'teamclaude run --'
        }
    }
}

if ((Test-Installed 'grok' 'grok') -and (Test-Integration 'ponytail-grok')) {
    $grokToml = Join-Path (Join-Path $HomeDir '.grok') 'config.toml'
    Invoke-Check 'Ponytail in Grok Build' {
        (Test-Path -LiteralPath $grokToml) -and ((Get-Content -LiteralPath $grokToml -Raw) -match 'ponytail')
    }
}

if (Test-Installed 't3code' 't3') {
    Write-Host 'T3 Code'
    Invoke-Check 'settings readable' { Test-JsonFile $T3SettingsPath }
    if (Test-JsonFile $T3SettingsPath) {
        foreach ($instance in @('opencode', 'cursor')) {
            Invoke-Check "T3 provider $instance binaryPath" { Test-T3BinaryPath $instance }
        }
    }
    $providers = @(
        'claudeAgent:claude-max:claude',
        'claude_pro:claude-pro:claude',
        'codex:codex:codex',
        'antigravity:antigravity:agy',
        'opencode:opencode:opencode'
    )
    foreach ($entry in $providers) {
        $partsList = $entry -split ':'
        $instance = $partsList[0]
        $part = $partsList[1]
        $bin = $partsList[2]
        $claudeSettings = Join-Path (Join-Path $HomeDir ".$part") 'settings.json'
        $shouldCheck = (Test-Recorded "t3-$part") -or (
            (-not (Test-Path -LiteralPath $RecordPath)) -and
            (Test-Command $bin) -and
            (($bin -ne 'claude') -or (Test-Path -LiteralPath $claudeSettings))
        )
        if ($shouldCheck) {
            $disabled = $false
            try {
                $cfg = (Get-Content -LiteralPath $T3SettingsPath -Raw | ConvertFrom-Json).providerInstances.$instance
                $disabled = ($null -ne $cfg) -and ($cfg.enabled -eq $false)
            } catch { }
            if ($disabled) { Write-Skip "T3 provider $instance (disabled in T3 Code)" }
            else { Invoke-Check "T3 provider $instance" { Get-T3Setting "providerInstances.$instance" } }
        }
    }
    if (Test-Recorded 't3-grok') {
        Invoke-Check 'T3 Grok provider' { Get-T3Setting 'providerInstances.cursor.driver' }
    }
    if ((Test-Installed 'serena' 'uvx') -and (Test-Integration 't3-serena')) {
        foreach ($server in @('serena', 'context7', 'grep')) {
            Invoke-Check "$server MCP" { Get-T3Setting "mcpServers.$server" }
        }
        Invoke-Check 'MCP gateway' { Get-T3Setting 'mcpGatewayEnabled' }
    }
}

if (Test-Installed 'teamclaude' 'teamclaude') {
    Write-Host 'TeamClaude'
    try {
        $resp = Invoke-RestMethod -Uri 'http://localhost:3456/teamclaude/status' -TimeoutSec 5 -ErrorAction Stop
        Write-Pass 'proxy answers'
        $activeAccounts = 0
        if ($resp.accounts) {
            foreach ($acc in $resp.accounts) {
                if ($acc.status -eq 'active') { $activeAccounts++ }
            }
        }
        if ($activeAccounts -ge 1) {
            Write-Pass "$activeAccounts active account(s)"
        }
        else {
            Write-Fail 'no active TeamClaude accounts (run teamclaude login)'
        }
    }
    catch {
        Write-Skip 'TeamClaude proxy not running (start manually with: teamclaude server --headless)'
    }
}

if (Test-Command 'git') {
    Invoke-Check 'Git identity set' {
        $email = & git config --global user.email 2>$null
        ($LASTEXITCODE -eq 0) -and (-not [string]::IsNullOrWhiteSpace($email))
    }
}
else {
    Write-Skip 'Git'
}

if (Test-Command 'gh') {
    & gh auth status *> $null
    if ($LASTEXITCODE -eq 0) {
        Write-Pass 'GitHub CLI signed in'
    }
    else {
        Write-Skip 'GitHub CLI sign-in (optional)'
    }
}
else {
    Write-Skip 'GitHub CLI sign-in (optional)'
}

Write-Host ''
if ($script:Fails -eq 0) {
    Write-Host 'All checks passed.'
}
else {
    Write-Host "$($script:Fails) check(s) failed."
}
exit $script:Fails
