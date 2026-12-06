# agent-setup

The coding-agent setup from the RailRiders server, ready to copy to another Linux server
(Ubuntu/Debian, ARM64 or x86_64). It makes Claude Code, Codex and Antigravity work as one team in
[T3 Code](https://t3.codes):

- **One pool of Claude subscriptions.** [teamclaude](https://github.com/KarpelesLab/teamclaude) puts
  every Claude account (Max, Pro, ...) behind one local proxy and moves to the next account at 98%
  of a limit. An Anthropic API key with the Max plan's monthly API credits comes last.
- **Handoffs between providers.** When an agent's provider reaches 95% of a usage limit, it
  commits, pushes, writes a continuation prompt and starts a new T3 Code thread on the next
  provider: Claude (Opus 5.5) → Codex (GPT-6.2 Astra) → Antigravity (Gemini 4 Neon) → Antigravity's
  Claude pool (Opus 5.5) → Claude. The Claude API credit is the last resort.
- **The same rules for every agent** (`agent-usage --install` writes them from one template):
  project files, co-author lines, spec and mockups, questions first and in a choice box, away mode
  (keep building without questions overnight), a ponytail review of the previous agent's work
  after every handoff, and Opus by default with Fable only where the owner chose it.
- **ponytail** (simplest working code) in all three agents.

Nothing secret is in this repository. Logins and keys are made on each server (step 3).

## What's where

| File | Installed to | What it does |
|---|---|---|
| `bin/agent-usage` | `~/.local/bin/agent-usage` | Reads every provider's usage, decides handoffs, warns from hooks, writes the global rules (the rule text is `RULE` in this file). `--help` lists its commands. |
| (written by `agent-usage --install`) | `~/.claude-max/CLAUDE.md`, `~/.claude-pro/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.gemini/GEMINI.md` | Every agent's global rules. |
| (written by `install.sh`) | `~/.claude-*/settings.json` | Sends Claude through teamclaude (`ANTHROPIC_BASE_URL`), the handoff hook, the ponytail status line. |
| `config/codex-hooks.json` | `~/.codex/hooks.json` | Codex's handoff hook. |
| `systemd/*` | `~/.config/systemd/user/` | teamclaude as a service, plus a watchdog that restarts it when it stops answering (checked every minute). |
| `install.sh` | | Sets up a fresh server; safe to run again. |
| `check.sh` | | Checks everything and prints PASS or FAIL for each part. |

## Setting up a new server

### 1. Before you start

```bash
sudo apt update && sudo apt install -y git curl python3 nodejs npm gh
```
Node 22 or later (`node -v`). Then install T3 Code from [t3.codes](https://t3.codes) and run
`t3 install` (the `t3` command) and `t3 up` (the background service and remote access).

### 2. Run the installer

```bash
git clone https://github.com/klxpt/agent-setup.git ~/Projects/agent-setup
cd ~/Projects/agent-setup && ./install.sh
```
It installs Claude Code, Codex, teamclaude, the Antigravity CLI and uv (for Serena), copies the
script, writes the rules, settings, hooks and services, turns on `linger` (asks for sudo once) and
sets your git name and email. One Claude config folder per Claude subscription: `.claude-max` and
`.claude-pro` by default, or set `CLAUDE_DIRS=".claude-a .claude-b"` before running it.

### 3. Logins (the installer offers each one; or run them yourself)

| What | Command | Notes |
|---|---|---|
| GitHub | `gh auth login --hostname github.com --git-protocol https --web` | Code at github.com/login/device. T3 Code's pull request tools use it. |
| Each Claude subscription | `teamclaude login --long-lived --name <name>` | One-year login; open the link, sign in with that account, paste the code. Renew before it runs out (`teamclaude status` shows the date). |
| API credits (last resort) | `teamclaude login --api` | Key from platform.claude.com → API keys. The Max plan includes monthly API credits: create the organization from claude.ai's settings, and **never** turn on auto-reload or add a card, so it stops at the credit instead of charging you. |
| Codex | `codex login` | Your ChatGPT account. |
| Antigravity | run `agy` once in your home folder | Your Google account. |

Then in Codex: run `codex`, open `/hooks` and **trust** the ponytail hooks and the `agent-usage`
hook.

### 4. Finish in T3 Code (its settings, not files)

1. **Providers:** add a Claude provider per subscription, each one running `claude` with its config
   folder (`CLAUDE_CONFIG_DIR=$HOME/.claude-max`, `.claude-pro`). Keep the command plain
   `claude`: the folders' `settings.json` already sends it through teamclaude. Enable Codex and
   Antigravity.
2. **MCP servers** (Settings, or ask an agent to use `t3_mcp_server_update`):
   - `serena`: command `~/.local/bin/uvx`, arguments
     `--from git+https://github.com/oraios/serena serena start-mcp-server --context ide`
   - `context7`: URL `https://mcp.context7.com/mcp`, header `CONTEXT7_API_KEY` (your key from
     context7.com; T3 Code stores it as a secret)
   - `grep`: URL `https://mcp.grep.app`
3. **Claude plugins** come from your claude.ai account (ponytail was uploaded under "My Uploads";
   superpowers is in Anthropic's directory), so each Claude folder gets them after its first login.
4. **Model ids:** if T3 Code names its providers or models differently on the new server, change
   the `T3` table at the top of `bin/agent-usage` (provider instance, model, options), copy it again
   and run `agent-usage --install`.

### 5. Check it

```bash
./check.sh
```
Every line should say PASS. It also shows every provider's usage and who would take over from
whom. It never starts an agent.

## Everyday use

- `agent-usage`: every provider's usage and the handoff order.
- `teamclaude status`: the Claude accounts, their limits and login dates.
- `agent-usage --check <claude|codex|antigravity|antigravity-claude>`: what agents run before each
  commit.
- Change a rule: edit `RULE` in `bin/agent-usage`, copy it to `~/.local/bin/`, run
  `agent-usage --install`, then commit it here.
- Test a handoff without a real limit: `AGENT_USAGE_FORCE=codex agent-usage --check codex` (in a
  throwaway project; the agent will follow it).

## Things to know

- If teamclaude stops, every Claude session stops with it; the watchdog restarts it within about a
  minute, and systemd restarts it after a crash.
- Codex's usage is read from its last session log, so after a quiet spell it can be out of date
  (a window whose reset time has passed counts as empty).
- Antigravity has no hooks: it checks its usage only when its rules tell it to (before commits).
- Away mode never deletes data, merges into main, deploys, spends money or changes secrets.
