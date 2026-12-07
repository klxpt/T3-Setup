# T3-Setup

The coding-agent setup from the RailRiders server, ready to copy to another Linux server
(Ubuntu/Debian, ARM64 or x86_64). It makes Claude Code, Codex and Antigravity (and optionally OpenCode and Grok Build) work as one team in
[T3 Code](https://t3.codes):

- **One pool of Claude subscriptions.** [teamclaude](https://github.com/KarpelesLab/teamclaude) puts
  every Claude account (Max, Pro, ...) behind one local proxy and moves to the next account at 98%
  of a limit. An Anthropic API key with the Max plan's monthly API credits comes last.
- **Handoffs between providers.** When an agent's provider reaches its threshold (90% for Claude,
  leaving headroom before teamclaude's 98% cutoff; 85% for Codex, whose parallel subagents can use 10% in a minute; 95% for the others), it commits, pushes, writes a
  continuation prompt and switches **the same T3 Code thread** in place to the next
  provider (via a tiny async `delegate_task` that runs `t3_thread_wait` → `t3_thread_configure` →
  `t3_thread_send` with `freshContext: true`, falling back to `t3_thread_launch` only if needed):
  Claude (Opus 5.5) → Codex (GPT-6.2 Sol) → Antigravity (Gemini 4 Neon) → Antigravity's
  Claude pool (Opus 5.5) → Claude. Then the Claude API credit, and only after that OpenCode's free
  DeepSeek V4.1 Flash, which hands the work back as soon as anything better is free again.
- **The same rules for every agent** (`agent-usage --install` writes them from one template):
  project files (create any missing one, with the format each is kept in), starting a new project
  (stack choice, architecture, helpful MCPs/plugins, milestones), co-author lines, concise
  scannable replies (needs-you steps first, short summary, heads-up), token economy (no
  play-by-play, short output, narrow reads, cheapest helper models, short project rule files), spec
  and mockups, questions first and in a choice box, away mode (keep building without questions
  overnight), a ponytail review of the previous agent's work after every handoff, a deep review of
  the whole branch before every pull request (and of a weaker model's work when taking over), and
  Opus by default with Fable 5.2 when stuck or unsure.
- **ponytail** (simplest working code) in every agent, at level **full** by default (a global rule).
  **Model tiers:** strong models for coding/review, cheap or free models (OpenCode free,
  Gemini 4 Hydrogen, Claude Haiku 5.5, GPT-6 Luna) for research, data and GitHub/log work, run as
  subagents. Codex defaults to GPT-6.2 Sol (Astra only for the hardest work); see `docs/MEMORY.md`.
  The extra **superpowers** add-on is no longer installed (it was sent with every request); existing
  installs are disabled.
- **More providers in one place.** The provider list, its order, models and rule files are in
  `providers.json`; OpenCode (free models) and Grok Build are ready there, switched off.

Nothing secret is in this repository. Logins and keys are made on each server (step 3).

## What's where

| File | Installed to | What it does |
|---|---|---|
| `bin/agent-usage` | `~/.local/bin/agent-usage` | Reads every provider's usage, decides handoffs, warns from hooks, writes the global rules (the rule text is `RULE` in this file). `--help` lists its commands. |
| `config/providers.json` | `~/.config/agent-usage/providers.json` (copied once, then yours) | The providers: handoff order, T3 Code instance and model, how usage is read, rule files. |
| (written by `agent-usage --install`) | every enabled provider's `rules` files | Every agent's global rules. |
| (written by `install.sh`) | `~/.claude-*/settings.json` | Sends Claude through teamclaude (`ANTHROPIC_BASE_URL`), the handoff hook, the ponytail status line. |
| `config/t3-settings.json` | merged into `~/.t3/userdata/settings.json` | T3 Code's MCP servers (Serena, Context7, grep), the MCP gateway (gives them to every provider) and the providers (one Claude provider per Claude folder, Codex, Antigravity). Only adds what is missing. |
| `config/ponytail-statusline.sh` | `~/.claude-max/ponytail-statusline.sh` | ponytail's status line for Claude. |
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
git clone https://github.com/klxpt/T3-Setup.git ~/Projects/T3-Setup
cd ~/Projects/T3-Setup && ./install.sh
```
It installs Claude Code, Codex, teamclaude, the Antigravity CLI and uv (for Serena), and offers
OpenCode and Grok Build. It copies the script, writes the rules, settings, hooks and services,
adds the MCP servers and providers to T3 Code (stopping it for a moment), installs the plugins
(ponytail everywhere), turns on `linger` (asks for sudo once)
and sets your git name and email. One Claude config folder per Claude subscription: `.claude-max` and
`.claude-pro` by default, or set `CLAUDE_DIRS=".claude-a .claude-b"` before running it.

### 3. Logins (the installer offers each one; or run them yourself)

| What | Command | Notes |
|---|---|---|
| GitHub | `gh auth login --hostname github.com --git-protocol https --web` | Code at github.com/login/device. T3 Code's pull request tools use it. |
| Each Claude subscription | `teamclaude login --long-lived --name <name>` | One-year login; open the link, sign in with that account, paste the code. Renew before it runs out (`teamclaude status` shows the date). |
| API credits (last resort) | `teamclaude login --api` | Key from platform.claude.com → API keys. The Max plan includes monthly API credits: create the organization from claude.ai's settings, and **never** turn on auto-reload or add a card, so it stops at the credit instead of charging you. |
| Each Claude folder | `CLAUDE_CONFIG_DIR=~/.claude-max claude`, then `/login` | That account's claude.ai plugins and connectors come with it. |
| Codex | `codex login` | Your ChatGPT account. |
| Grok Build (optional) | `grok login` | Your X/xAI account; T3 Code needs a paid plan. |
| OpenCode (optional) | `opencode auth login -p opencode` | Paste a key from opencode.ai/console → Account → Personal API keys. Free models work without it. |
| Antigravity | run `agy` once in your home folder | Your Google account. |

Then in Codex: run `codex`, open `/hooks` and **trust** the ponytail hooks and the `agent-usage`
hook.

### 4. Finish in T3 Code

The installer has added the providers and MCP servers. What's left:

1. **Context7 key** (optional; it works without one, with lower limits): Settings → MCP servers →
   context7 → header `CONTEXT7_API_KEY` = your key from context7.com. T3 Code stores it as a
   secret, so it isn't in this repository.
2. **Model ids:** if T3 Code names its providers or models differently on the new server, change
   `t3` in `~/.config/agent-usage/providers.json` (ask an agent to call `orchestrator_capabilities`
   to see the ids).

### 5. Check it

```bash
./check.sh
```
Every line should say PASS. It also shows every provider's usage and who would take over from
whom. It never starts an agent.

## Everyday use

- `agent-usage`: every provider's usage and the handoff order.
- `teamclaude status`: the Claude accounts, their limits and login dates.
- `agent-usage --check <name>` (a provider's `name`): what agents run before each commit.
- Change a rule: edit `RULE` in `bin/agent-usage`, copy it to `~/.local/bin/`, run
  `agent-usage --install`, then commit it here.
- Test a handoff without a real limit: `AGENT_USAGE_FORCE=codex agent-usage --check codex` (in a
  throwaway project; the agent will follow it). A comma list marks several as full, and `api`
  marks the API credit as used up: `AGENT_USAGE_FORCE=claude,codex,antigravity,antigravity-claude,api`.

## Adding a provider

1. Install its command line tool, sign in, and add ponytail if it has plugins.
2. Enable it in T3 Code (Settings → Providers) and find its instance and model ids (ask an agent
   to call `orchestrator_capabilities`, or start a thread with it).
3. Add an entry (without the `//` comments: the file is plain JSON) to
   `~/.config/agent-usage/providers.json` and to `config/providers.json` here:

   ```jsonc
   {
     "name": "opencode",                     // what agents pass to agent-usage --check
     "app": "OpenCode",                      // used in co-author lines
     "enabled": true,
     "usage": {"type": "none"},              // teamclaude | codex-log | agy (+ "pool") | none
     "t3": {"instanceId": "opencode", "model": "opencode/big-pickle", "options": {}},
     "rules": ["~/.config/opencode/AGENTS.md"] // its global rules file(s)
   }
   ```
   Its place in the list is its place in the handoff order. `"last_resort": true` puts it after
   the Claude API credit instead, and makes it hand back as soon as anything else is free. `"deep_review": true`
   makes whoever takes over from it do a deep review of its work (every commit, every changed
   file, tests, notes; the rule is "Deep review" in `RULE`), for weaker models. `"usage": {"type": "none"}` means
   "unknown", which counts as free: it is always a possible next provider and never hands off by
   itself. A tool that reports its usage somehow gets a reader function in `USAGE_READERS` in
   `bin/agent-usage`. Optional: `threshold` (overrides the default `0.95` for one provider, e.g.
   `0.9` for Claude), `owner_choice_model` (a model only used where the owner chose it,
   like Fable) and `model_lookup` (where the app records its model; only `codex-log` so far).
4. Run `agent-usage --install` (writes its rules) and `./check.sh`.

**Ready but off:**
- **OpenCode** is on, as `"last_resort": true` (owner, 2026-12-06): it comes after the Claude API
  credit and hands back once a subscription or the credit is free. It uses the best free coding
  model, `opencode/deepseek-v4.1-flash-free` (OpenCode Zen's free models are "free for a limited
  time"; `opencode models` lists them). In T3 Code its **Binary path** must be
  `~/.opencode/bin/opencode` (T3 Code's service doesn't see `~/.local/bin`); the installer sets it.
- **Grok Build** (`grok`, T3 Code's `cursor` instance) needs a **paid** xAI plan to work in T3
  Code (owner, 2026-12-06), so it stays off. With one: `grok login`, enable it in T3 Code (Binary
  path `~/.grok/bin/grok` if it isn't found), set its `t3.model` and `"enabled": true`.

## Things to know

- If teamclaude stops, every Claude session stops with it; the watchdog restarts it within about a
  minute, and systemd restarts it after a crash.
- Codex's usage is read from its last session log, so after a quiet spell it can be out of date
  (a window whose reset time has passed counts as empty).
- Antigravity has no hooks: it checks its usage only when its rules tell it to (before commits).
- Away mode never deletes data, merges into main, deploys, spends money or changes secrets.
