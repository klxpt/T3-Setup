#Requires -Version 5.1
<#
.SYNOPSIS
    Install selected T3-Setup components as the current user on Windows.
.DESCRIPTION
    Mirrors install.sh for Windows PowerShell 5.1+.
    Additive only; stores no secrets in the repository; registers no boot/startup/logon services.
#>
[CmdletBinding()]
param(
    [switch]$NoLogin,
    [switch]$OpenCodeGo,
    [switch]$Help,
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$Parts
)

$ErrorActionPreference = 'Stop'

# Bypass the teamclaude alias from $PROFILE: it refuses to run while the proxy is down.
$script:RealClaude = Get-Command claude -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if ($script:RealClaude) { function claude { & $script:RealClaude.Source @args } }

$Here = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Definition }
$HomeDir = $env:USERPROFILE
$BinDir = Join-Path $HomeDir '.local\bin'
$CfgDir = if ($env:XDG_CONFIG_HOME) { $env:XDG_CONFIG_HOME } else { Join-Path $HomeDir '.config' }
$T3Home = if ($env:T3CODE_HOME) { $env:T3CODE_HOME } else { Join-Path $HomeDir '.t3' }
$CodexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HomeDir '.codex' }

$ValidComponents = @(
    't3code', 'teamclaude', 'claude-default', 'claude-max', 'claude-pro',
    'codex', 'antigravity', 'opencode', 'serena', 'ponytail', 'agent-usage', 'grok'
)
$DefaultComponents = @(
    't3code', 'teamclaude', 'claude-default', 'claude-max', 'claude-pro',
    'codex', 'antigravity', 'opencode', 'serena', 'ponytail', 'agent-usage'
)

function Show-Usage {
    @'
Usage: .\install.ps1 [-NoLogin] [-OpenCodeGo] [component ...]
Default: t3code teamclaude claude-default claude-max claude-pro codex antigravity opencode serena ponytail agent-usage
Specify component names to install only those parts. 'grok' is opt-in and disabled in T3 Code.
Select companion parts together to wire them up (e.g. t3code codex serena ponytail agent-usage).
-OpenCodeGo seeds the Go handoff model for a fresh OpenCode and agent-usage setup.
'@ | Write-Host
}

if ($Help) {
    Show-Usage
    exit 0
}

$SelectedParts = New-Object System.Collections.Generic.List[string]
if ($Parts -and $Parts.Count -gt 0) {
    foreach ($arg in $Parts) {
        if ($arg -eq '-h' -or $arg -eq '--help') {
            Show-Usage
            exit 0
        }
        if ($ValidComponents -contains $arg) {
            if (-not $SelectedParts.Contains($arg)) {
                $SelectedParts.Add($arg)
            }
        }
        else {
            Show-Usage
            exit 2
        }
    }
}
else {
    foreach ($c in $DefaultComponents) {
        $SelectedParts.Add($c)
    }
}

function Test-Selected {
    param([string]$Name)
    return $SelectedParts.Contains($Name)
}

if ($OpenCodeGo) {
    if (-not (Test-Selected 'opencode') -or -not (Test-Selected 'agent-usage')) {
        [Console]::Error.WriteLine('-OpenCodeGo requires selecting opencode and agent-usage.')
        exit 2
    }
    $SelectedParts.Add('opencode-go')
}

function Test-Command {
    param([string]$Name)
    return [bool](Get-Command $Name -ErrorAction SilentlyContinue)
}

function Invoke-Timeout {
    # Run a non-interactive probe in a child job so a CLI waiting on input cannot hang the installer.
    param([scriptblock]$Block, [int]$Seconds = 90)
    # The job starts in a different directory, so pass the caller's and rebuild the block from text (callers use no outer variables).
    $job = Start-Job -ScriptBlock { param($dir, $code) Set-Location $dir; & ([scriptblock]::Create($code)) } -ArgumentList $PWD.Path, $Block.ToString()
    try {
        if (Wait-Job $job -Timeout $Seconds) { return Receive-Job $job }
        Write-Warning "Timed out after ${Seconds}s: $($Block.ToString().Trim())"
        Stop-Job $job -ErrorAction SilentlyContinue
    }
    finally { Remove-Job $job -Force -ErrorAction SilentlyContinue }
}

function Write-Say {
    param([string]$Message)
    Write-Host "`n== $Message"
}

function Confirm-Action {
    param([string]$Prompt)
    if (-not [Environment]::UserInteractive -or [Console]::IsInputRedirected) {
        return $false
    }
    $answer = Read-Host "$Prompt [y/N]"
    return ($answer -match '^[yY]$')
}

function Copy-Missing {
    param(
        [string]$Source,
        [string]$Destination
    )
    if (-not (Test-Path -LiteralPath $Destination)) {
        $parent = Split-Path -Parent $Destination
        if ($parent -and -not (Test-Path -LiteralPath $parent)) {
            New-Item -ItemType Directory -Path $parent -Force | Out-Null
        }
        Copy-Item -LiteralPath $Source -Destination $Destination
    }
}

function Write-Utf8NoBom {
    param(
        [string]$Path,
        [string]$Content
    )
    $parent = Split-Path -Parent $Path
    if ($parent -and -not (Test-Path -LiteralPath $parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
    }
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($Path, $Content, $utf8NoBom)
}

function Add-ToUserPath {
    param([string]$Directory)
    $normalized = $Directory.TrimEnd('\')
    $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    $entries = @()
    if ($userPath) {
        $entries = $userPath -split ';' | Where-Object { $_ -ne '' }
    }
    $exists = $false
    foreach ($entry in $entries) {
        if ($entry.TrimEnd('\').Equals($normalized, [System.StringComparison]::OrdinalIgnoreCase)) {
            $exists = $true
            break
        }
    }
    if (-not $exists) {
        $newPath = if ($userPath) { "$userPath;$Directory" } else { $Directory }
        [Environment]::SetEnvironmentVariable('Path', $newPath, 'User')
        Write-Host "Added $Directory to user PATH."
    }

    # Also ensure the current process PATH includes it at the front.
    $procEntries = $env:PATH -split ';'
    $inProc = $false
    foreach ($entry in $procEntries) {
        if ($entry.TrimEnd('\').Equals($normalized, [System.StringComparison]::OrdinalIgnoreCase)) {
            $inProc = $true
            break
        }
    }
    if (-not $inProc) {
        $env:PATH = "$Directory;$env:PATH"
    }
}

# Locate Python 3
$PythonExe = $null
$PythonPrefixArgs = @()
if (Test-Command 'python') {
    try {
        $pyVer = & python --version 2>&1
        if ($LASTEXITCODE -eq 0 -and "$pyVer" -match 'Python 3\.') {
            $PythonExe = 'python'
        }
    }
    catch {
        $PythonExe = $null
    }
}
if (-not $PythonExe -and (Test-Command 'py')) {
    try {
        $pyVer = & py -3 --version 2>&1
        if ($LASTEXITCODE -eq 0 -and "$pyVer" -match 'Python 3\.') {
            $PythonExe = 'py'
            $PythonPrefixArgs = @('-3')
        }
    }
    catch {
        $PythonExe = $null
    }
}
if (-not $PythonExe) {
    [Console]::Error.WriteLine('Install Python 3 first.')
    exit 1
}

function Invoke-SetupPy {
    param(
        [string[]]$SetupArgs,
        [switch]$AllowProbeExit
    )
    $setupScript = Join-Path (Join-Path $Here 'config') 'setup.py'
    $allArgs = @($PythonPrefixArgs) + @('-I', $setupScript) + $SetupArgs
    & $PythonExe @allArgs
    $code = $LASTEXITCODE
    if ($AllowProbeExit) {
        return $code
    }
    if ($code -ne 0) {
        throw "setup.py $($SetupArgs -join ' ') failed with exit code $code"
    }
    return $code
}

# Ensure directories and PATH
New-Item -ItemType Directory -Path $BinDir -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $CfgDir 't3-setup') -Force | Out-Null
Add-ToUserPath -Directory $BinDir

$extraBinDirs = @(
    (Join-Path $HomeDir '.opencode\bin'),
    (Join-Path $env:APPDATA 'npm')
)
foreach ($d in $extraBinDirs) {
    if ((Test-Path -LiteralPath $d) -and ($env:PATH -notlike "*$d*")) {
        $env:PATH = "$d;$env:PATH"
    }
}

$TmpDir = Join-Path ([System.IO.Path]::GetTempPath()) ("t3-setup-" + [System.Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $TmpDir -Force | Out-Null

try {
    $ClaudeDirs = New-Object System.Collections.Generic.List[string]
    foreach ($d in @('claude-default', 'claude-max', 'claude-pro')) {
        if (Test-Selected $d) {
            if ($d -eq 'claude-default') {
                $ClaudeDirs.Add('.claude')
            }
            else {
                $ClaudeDirs.Add(".$d")
            }
        }
    }

    # Interactive `claude` goes through teamclaude's account pool in PowerShell profile if desired.
    if ((Test-Selected 'teamclaude') -and $PROFILE) {
        $profileContent = if (Test-Path -LiteralPath $PROFILE) { Get-Content -LiteralPath $PROFILE -Raw } else { '' }
        if ($profileContent -notmatch 'teamclaude run --') {
            $addition = "`r`n# teamclaude alias`r`nfunction claude { teamclaude run -- @args }`r`n"
            Write-Utf8NoBom -Path $PROFILE -Content ($profileContent + $addition)
        }
    }

    # Install npm-based provider CLIs if missing
    $Packages = New-Object System.Collections.Generic.List[string]
    if ($ClaudeDirs.Count -gt 0 -and -not (Test-Command 'claude')) {
        $Packages.Add('@anthropic-ai/claude-code')
    }
    if ((Test-Selected 'codex') -and -not (Test-Command 'codex')) {
        $Packages.Add('@openai/codex')
    }
    if ((Test-Selected 'teamclaude') -and -not (Test-Command 'teamclaude')) {
        $Packages.Add('@karpeleslab/teamclaude')
    }
    if ($Packages.Count -gt 0) {
        Write-Say 'Install provider CLIs via npm'
        if (-not (Test-Command 'npm')) {
            [Console]::Error.WriteLine('Install Node.js and npm first.')
            exit 1
        }
        & npm install -g @Packages
        if ($LASTEXITCODE -ne 0) {
            throw "npm install failed with exit code $LASTEXITCODE"
        }
    }

    # Other CLIs
    if ((Test-Selected 't3code') -and -not (Test-Command 't3')) {
        Write-Warning 't3 CLI not found on PATH. Install T3 Code for Windows first if not already installed.'
    }
    if ((Test-Selected 'antigravity') -and -not (Test-Command 'agy')) {
        Write-Warning 'agy CLI not found on PATH. Install Antigravity CLI for Windows if needed.'
    }
    if ((Test-Selected 'opencode') -and -not (Test-Command 'opencode')) {
        # OpenCode 2 has no Windows package-manager or installer-script path; npm is the supported one.
        if (Test-Command 'npm') {
            Write-Say 'Install OpenCode'
            & npm install -g '@opencode/cli'
            # PS 5.1 turns any native stderr under 2>$null into a terminating error with Stop.
            try { $npmBin = (& npm prefix -g 2>$null | Select-Object -First 1) } catch { $npmBin = $null }
            if ($npmBin -and (($env:Path -split ';') -notcontains $npmBin)) { $env:Path = "$npmBin;$env:Path" }
        }
        if (-not (Test-Command 'opencode')) {
            Write-Warning 'opencode CLI not found. Install Node.js, then run: npm install -g @opencode/cli (open a new terminal afterwards)'
        }
    }
    if ((Test-Selected 'opencode') -and (Test-Command 'opencode')) {
        try { $ocVerOut = & opencode --version 2>$null } catch { $ocVerOut = $null }
        if ($LASTEXITCODE -eq 0 -and "$ocVerOut" -match '(\d+)') {
            $major = [int]$Matches[1]
            if ($major -lt 2) {
                & opencode upgrade --major
            }
        }
    }
    if ((Test-Selected 'grok') -and -not (Test-Command 'grok')) {
        Write-Warning 'grok CLI not found on PATH. Install Grok CLI for Windows if needed.'
    }
    if ((Test-Selected 'serena') -and -not (Test-Command 'uvx')) {
        Write-Say 'Install uv / uvx'
        $uvInstaller = Join-Path $TmpDir 'uv-install.ps1'
        Invoke-RestMethod -Uri 'https://astral.sh/uv/install.ps1' -OutFile $uvInstaller
        & $uvInstaller
    }

    # Configure agent-usage and Task Scheduler watchdogs
    if (Test-Selected 'agent-usage') {
        Write-Say 'Configure agent-usage'
        foreach ($scriptName in @('agent-usage', 'dispatch', 'loop', 'agent-workflow-stats', 'mem-watchdog', 'strata-panel', 't3-setup-gui')) {
            $src = Join-Path (Join-Path $Here 'bin') $scriptName
            $dst = Join-Path $BinDir $scriptName
            Copy-Item -LiteralPath $src -Destination $dst -Force

            $shimPath = Join-Path $BinDir "$scriptName.cmd"
            $shimContent = @"
@echo off
where py >nul 2>nul
if %ERRORLEVEL%==0 (
    py -3 "%~dp0$scriptName" %*
) else (
    python "%~dp0$scriptName" %*
)
"@
            Write-Utf8NoBom -Path $shimPath -Content $shimContent
        }

        & (Join-Path $BinDir 'agent-usage.cmd') --self-test
        if ($LASTEXITCODE -ne 0) { throw 'agent-usage --self-test failed' }
        & (Join-Path $BinDir 'dispatch.cmd') --self-test
        if ($LASTEXITCODE -ne 0) { throw 'dispatch --self-test failed' }
        & (Join-Path $BinDir 'loop.cmd') --self-test
        if ($LASTEXITCODE -ne 0) { throw 'loop --self-test failed' }
        & (Join-Path $BinDir 'strata-panel.cmd') --self-test
        if ($LASTEXITCODE -ne 0) { throw 'strata-panel --self-test failed' }
        & (Join-Path $BinDir 't3-setup-gui.cmd') --self-test
        if ($LASTEXITCODE -ne 0) { throw 't3-setup-gui --self-test failed' }

        Write-Say 'Install the temp cleaner and memory watchdog'
        & (Join-Path $BinDir 'mem-watchdog.cmd') --self-test
        if ($LASTEXITCODE -ne 0) { throw 'mem-watchdog --self-test failed' }

        $registerScript = Join-Path (Join-Path $Here 'windows') 'register-tasks.ps1'
        if ((Test-Selected 't3code')) {
            & $registerScript -IncludeT3Watchdog -BinDir $BinDir -IncludeTeamClaude:((Test-Selected 'teamclaude') -and (Test-Command 'teamclaude'))
        }
        else {
            & $registerScript -BinDir $BinDir
        }

        $rulesFile = Join-Path $TmpDir 'rules.json'
        $provArgs = @('providers', $rulesFile) + $SelectedParts.ToArray()
        Invoke-SetupPy -SetupArgs $provArgs | Out-Null

        $prevAgentUsageCfg = $env:AGENT_USAGE_CONFIG
        try {
            $env:AGENT_USAGE_CONFIG = $rulesFile
            & (Join-Path $BinDir 'agent-usage.cmd') --install
            if ($LASTEXITCODE -ne 0) { throw 'agent-usage --install failed' }
        }
        finally {
            if ($null -eq $prevAgentUsageCfg) {
                Remove-Item Env:\AGENT_USAGE_CONFIG -ErrorAction SilentlyContinue
            }
            else {
                $env:AGENT_USAGE_CONFIG = $prevAgentUsageCfg
            }
        }
    }

    if (Test-Selected 'teamclaude') {
        Write-Say 'Configure TeamClaude'
        Invoke-SetupPy -SetupArgs @('teamclaude') | Out-Null
        Write-Host 'Note: TeamClaude starts at logon through the \T3-Setup\teamclaude task (start it now with: Start-ScheduledTask -TaskPath \T3-Setup\ -TaskName teamclaude).'
    }

    $Integrations = New-Object System.Collections.Generic.List[string]
    foreach ($dir in $ClaudeDirs) {
        $claudeArgs = @('claude', $dir) + $SelectedParts.ToArray()
        Invoke-SetupPy -SetupArgs $claudeArgs | Out-Null

        $agentsDir = Join-Path (Join-Path $HomeDir $dir) 'agents'
        New-Item -ItemType Directory -Path $agentsDir -Force | Out-Null
        Copy-Missing `
            -Source (Join-Path (Join-Path $Here 'config') 'claude-explore.md') `
            -Destination (Join-Path $agentsDir 'Explore.md')
        $Integrations.Add("explore-$dir")

        if ((Test-Selected 'ponytail') -and ($dir -eq '.claude-max')) {
            Copy-Missing `
                -Source (Join-Path (Join-Path $Here 'config') 'ponytail-statusline.sh') `
                -Destination (Join-Path (Join-Path $HomeDir $dir) 'ponytail-statusline.sh')
        }
        if ($dir -ne '.claude') {
            if (Test-Selected 'agent-usage') { $Integrations.Add("hook-$dir") }
            if (Test-Selected 'teamclaude') { $Integrations.Add("proxy-$dir") }
        }
    }

    if (Test-Selected 'codex') {
        Invoke-SetupPy -SetupArgs @('codex-defaults', 'write') | Out-Null
        if (Test-Selected 'agent-usage') {
            Invoke-SetupPy -SetupArgs @('codex') | Out-Null
            $Integrations.Add('hook-codex')
        }
    }

    if (Test-Selected 't3code') {
        Write-Say 'Configure T3 Code'
        $probeArgs = @('t3', 'probe', $T3Home) + $SelectedParts.ToArray()
        $probeCode = Invoke-SetupPy -SetupArgs $probeArgs -AllowProbeExit
        if ($probeCode -eq 3) {
            $writeArgs = @('t3', 'write', $T3Home) + $SelectedParts.ToArray()
            Invoke-SetupPy -SetupArgs $writeArgs | Out-Null
        }
        elseif ($probeCode -ne 0) {
            throw "setup.py t3 probe failed with exit code $probeCode"
        }

        foreach ($component in @('claude-max', 'claude-pro', 'codex', 'antigravity', 'opencode', 'grok', 'serena')) {
            if (Test-Selected $component) {
                $Integrations.Add("t3-$component")
            }
        }
    }

    if (-not $NoLogin) {
        Write-Say 'Optional interactive logins'
        if ((Test-Selected 'teamclaude') -and (Test-Command 'teamclaude')) {
            while (Confirm-Action 'Add a subscription to TeamClaude?') {
                $label = Read-Host 'Account label (e.g. max or pro)'
                & teamclaude login --long-lived --name $label
            }
            if (Confirm-Action 'Add an Anthropic API credit account to TeamClaude?') {
                & teamclaude login --api
            }
        }
        if (Test-Command 'claude') {
            foreach ($dir in $ClaudeDirs) {
                if (Confirm-Action "Sign into ~/$dir (type /login then /exit)?") {
                    $prevClaudeCfg = $env:CLAUDE_CONFIG_DIR
                    try {
                        $env:CLAUDE_CONFIG_DIR = Join-Path $HomeDir $dir
                        & claude
                    }
                    finally {
                        if ($null -eq $prevClaudeCfg) {
                            Remove-Item Env:\CLAUDE_CONFIG_DIR -ErrorAction SilentlyContinue
                        }
                        else {
                            $env:CLAUDE_CONFIG_DIR = $prevClaudeCfg
                        }
                    }
                }
            }
        }
        if ((Test-Selected 'codex') -and (Test-Command 'codex') -and (Confirm-Action 'Sign into Codex using a device code?')) {
            & codex login --device-auth
        }
        if ((Test-Selected 'antigravity') -and (Test-Command 'agy') -and (Confirm-Action 'Sign into Antigravity?')) {
            Push-Location $HomeDir
            try { & agy } finally { Pop-Location }
        }
        if ((Test-Selected 'opencode') -and (Test-Command 'opencode') -and (Confirm-Action 'Sign into an OpenCode provider?')) {
            & opencode auth login
        }
        if ((Test-Selected 'grok') -and (Test-Command 'grok') -and (Confirm-Action 'Sign into Grok Build?')) {
            & grok login
        }
    }

    if (Test-Selected 'ponytail') {
        Write-Say 'Install Ponytail in the selected providers'
        if (Test-Command 'claude') {
            foreach ($dir in $ClaudeDirs) {
                $prevClaudeCfg = $env:CLAUDE_CONFIG_DIR
                try {
                    $env:CLAUDE_CONFIG_DIR = Join-Path $HomeDir $dir
                    $pluginList = ''
                    try { $pluginList = (Invoke-Timeout { & claude plugin list 2>$null }) -join "`n" } catch { $pluginList = '' }
                    if ($pluginList -notmatch 'ponytail@') {
                        $mktList = ''
                        try { $mktList = (Invoke-Timeout { & claude plugin marketplace list 2>$null }) -join "`n" } catch { $mktList = '' }
                        if ($mktList -notmatch 'ponytail') {
                            Invoke-Timeout { & claude plugin marketplace add DietrichGebert/ponytail } | Out-Host
                        }
                        Invoke-Timeout { & claude plugin install ponytail@ponytail } | Out-Host
                    }
                }
                finally {
                    if ($null -eq $prevClaudeCfg) {
                        Remove-Item Env:\CLAUDE_CONFIG_DIR -ErrorAction SilentlyContinue
                    }
                    else {
                        $env:CLAUDE_CONFIG_DIR = $prevClaudeCfg
                    }
                }
            }
        }

        if ((Test-Selected 'codex') -and (Test-Command 'codex')) {
            $codexPlugins = ''
            try { $codexPlugins = (Invoke-Timeout -Seconds 15 { & codex plugin list 2>$null }) -join "`n" } catch { $codexPlugins = '' }
            if ($codexPlugins -notmatch 'ponytail@ponytail') {
                $codexMkt = ''
                try { $codexMkt = (Invoke-Timeout { & codex plugin marketplace list 2>$null }) -join "`n" } catch { $codexMkt = '' }
                if ($codexMkt -notmatch 'ponytail') {
                    Invoke-Timeout { & codex plugin marketplace add DietrichGebert/ponytail } | Out-Host
                }
                Invoke-Timeout { & codex plugin add ponytail@ponytail } | Out-Host
            }
        }

        if (Test-Selected 'codex') {
            $codexToml = Join-Path $CodexHome 'config.toml'
            $tomlText = if (Test-Path -LiteralPath $codexToml) { Get-Content -LiteralPath $codexToml -Raw } else { '' }
            if ($tomlText -notmatch [regex]::Escape('[plugins."superpowers@openai-curated-remote"]')) {
                $append = "`n[plugins.`"superpowers@openai-curated-remote`"]`nenabled = false`n"
                Write-Utf8NoBom -Path $codexToml -Content ($tomlText + $append)
            }
        }

        if ((Test-Selected 'antigravity') -and (Test-Command 'agy')) {
            Push-Location $HomeDir
            try {
                $agyPlugins = ''
                try { $agyPlugins = (Invoke-Timeout { & agy plugin list 2>$null }) -join "`n" } catch { $agyPlugins = '' }
                if ($agyPlugins -notmatch 'ponytail \(enabled') {
                    Invoke-Timeout { & agy plugin install https://github.com/DietrichGebert/ponytail } | Out-Host
                }
            }
            finally {
                Pop-Location
            }
        }

        if (Test-Selected 'opencode') {
            Invoke-SetupPy -SetupArgs @('opencode') | Out-Null
        }

        foreach ($component in @('claude-default', 'claude-max', 'claude-pro', 'codex', 'antigravity', 'opencode', 'grok')) {
            if (Test-Selected $component) {
                $Integrations.Add("ponytail-$component")
            }
        }

        if (Test-Selected 'grok') {
            $grokToml = Join-Path (Join-Path $HomeDir '.grok') 'config.toml'
            $grokText = if (Test-Path -LiteralPath $grokToml) { Get-Content -LiteralPath $grokToml -Raw } else { '' }
            if (($grokText -notmatch 'ponytail') -and (Test-Command 'grok')) {
                & grok plugin install DietrichGebert/ponytail --trust
            }
        }
    }

    if (Test-Selected 'antigravity') {
        if (Test-Command 'agy') {
            Push-Location $HomeDir
            try {
                $agyPlugins = ''
                try { $agyPlugins = (Invoke-Timeout { & agy plugin list 2>$null }) -join "`n" } catch { $agyPlugins = '' }
                if ($agyPlugins -match 'superpowers \(enabled') {
                    Invoke-Timeout { & agy plugin disable superpowers } | Out-Host
                }
            }
            finally {
                Pop-Location
            }
        }
        Invoke-SetupPy -SetupArgs @('antigravity') | Out-Null
    }

    # Record installed components
    $recordPath = Join-Path (Join-Path $CfgDir 't3-setup') 'components'
    $allComponents = New-Object System.Collections.Generic.List[string]
    if (Test-Path -LiteralPath $recordPath) {
        foreach ($line in (Get-Content -LiteralPath $recordPath)) {
            if ($line.Trim()) { $allComponents.Add($line.Trim()) }
        }
    }
    foreach ($item in $SelectedParts) { $allComponents.Add($item) }
    foreach ($item in $Integrations) { $allComponents.Add($item) }

    $uniqueSorted = $allComponents | Sort-Object -Unique
    Write-Utf8NoBom -Path $recordPath -Content (($uniqueSorted -join "`n") + "`n")

    Write-Say 'Done. Run .\check.ps1 to verify your Windows setup.'
}
finally {
    if (Test-Path -LiteralPath $TmpDir) {
        Remove-Item -LiteralPath $TmpDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}
