# Set up T3 Code on a Windows machine

This is the Windows counterpart to [VPS-SETUP.md](VPS-SETUP.md): a local Windows 10/11 PC instead of an Ubuntu VM. It installs the same managed config in `config/` with PowerShell 5.1+ scripts. The parts that touch Windows Task Scheduler and `check.ps1` are still unverified on a real Windows PC — see [section 5](#5-status-not-yet-verified-on-windows).

## 1. Prerequisites

Use Windows 10 or 11. Windows PowerShell 5.1 ships with both; check it, then install the tools you don't have. `winget` is the App Installer from the Microsoft Store.

```powershell
$PSVersionTable.PSVersion          # 5.1 or higher
winget --version
git --version
py --version                       # Python 3.11+
node --version
npm --version
```

```powershell
winget install --id Git.Git -e
winget install --id Python.Python.3.11 -e
winget install --id OpenJS.NodeJS.LTS -e
winget install --id GitHub.cli -e
```

Set your Git identity before installing. Your home is `$env:USERPROFILE`; use it for the config directories in section 4. Run these from a normal PowerShell prompt, not an elevated one, unless an install asks for administrator rights.

```powershell
git config --global user.name 'YOUR_NAME'
git config --global user.email 'YOUR_GIT_EMAIL'
```

## 2. Quick install

```powershell
git clone https://github.com/klxpt/T3-Setup.git "$env:USERPROFILE\Projects\T3-Setup"
cd "$env:USERPROFILE\Projects\T3-Setup"
.\install.ps1 -Help
.\install.ps1 -NoLogin
```

The default install includes T3 Code, TeamClaude, the three Claude folders, Codex, Antigravity, OpenCode, Serena/Context7/grep, Ponytail and agent-usage. Grok Build is opt-in. To install a subset on a fresh machine, replace the `.\install.ps1 -NoLogin` line with the components you want. Select companions together to wire them up.

```powershell
# Example with Codex, MCP, Ponytail and handoff rules.
.\install.ps1 -NoLogin t3code codex serena ponytail agent-usage

# Example with direct Claude Pro sign-in.
.\install.ps1 -NoLogin t3code claude-pro ponytail agent-usage
```

`-NoLogin` skips any interactive sign-in so you can log in yourself in section 4. Re-running the installer preserves existing settings and login data. Finish any running T3 turn before re-running it, since a settings or PATH change may need T3 Code restarted.

T3 Code generates its version-specific service config, and the installer adds the provider binaries to your user PATH. Open a new PowerShell window after the install so PATH takes effect.

## 3. Watchdogs on Windows

The three systemd timers from the Linux install become scheduled tasks in the `\T3-Setup\` folder in Windows Task Scheduler:

- `mem-watchdog` — warns when temp space runs low
- `t3-tmp-clean` — clears stale T3 temp files
- `agent-usage-watchdog` — refreshes agent-usage data

They run on a periodic schedule. There is **no Windows startup or logon trigger** — nothing runs them at boot or when you sign in — and each task is invoked with `--if-t3-running`, so it exits without acting unless T3 Code is currently running. Neither T3 Code nor TeamClaude is registered to start at boot; start T3 Code yourself when you want it.

Inspect the tasks from PowerShell or open `taskschd.msc` and look under **Task Scheduler Library → T3-Setup**.

```powershell
Get-ScheduledTask -TaskPath '\T3-Setup\' | Format-Table TaskName, State
```

## 4. Sign in to the providers you installed

These are the same cross-platform CLIs as in the VPS guide; on Windows the differences are `$env:` variable syntax and `$env:USERPROFILE` for paths. Use your own browser sign-in for each account. Run each selected command separately.

**Claude Code.** Set the config directory per instance before launching `claude`. Type `/login` for the intended account and `/exit` when done.

```powershell
$env:CLAUDE_CONFIG_DIR = "$env:USERPROFILE\.claude"; claude
$env:CLAUDE_CONFIG_DIR = "$env:USERPROFILE\.claude-max"; claude
$env:CLAUDE_CONFIG_DIR = "$env:USERPROFILE\.claude-pro"; claude
```

**TeamClaude.** Add each account with its own browser sign-in. It generates or stores its local proxy key, account records and TLS material in its config directory. The [template](../config/teamclaude.json) starts with an empty account list. Renew subscription logins before their expiry; leave billing auto-reload off if you only use included credits.

```powershell
teamclaude login --long-lived --name max
teamclaude login --long-lived --name pro
teamclaude status
```

If you explicitly want an Anthropic API account as the last resort, use `teamclaude login --api` and enter it at the prompt.

**Codex.** Use device authentication, then open `/hooks` in Codex and trust the agent-usage and Ponytail hooks you installed.

```powershell
codex login --device-auth
codex login status
codex
```

**Antigravity.** Sign in with Google using the browser flow shown by the CLI. Run it from your home directory.

```powershell
cd $env:USERPROFILE
agy
```

**OpenCode.** Free models need no paid subscription. For OpenCode Go, subscribe in the [OpenCode console](https://opencode.ai/console), copy the issued API key, select **OpenCode Go** in the login picker and paste it at the prompt.

```powershell
opencode auth login
opencode models
```

**GitHub CLI.** Needed for GitHub PRs and private repository access.

```powershell
gh auth login --hostname github.com --git-protocol https --web
gh auth setup-git
gh auth status
```

## 5. Status: not yet verified on Windows

The Windows port was written on this Linux VPS, with no Windows host to test on. Task Scheduler registration and `check.ps1` in particular have **not** been run on a Windows PC yet. After the first install on your machine, run `.\check.ps1` and paste back its output, and confirm the three tasks under `\T3-Setup\` stay dormant while T3 Code is closed. Until then, treat the scheduled-task behaviour as provisional.
