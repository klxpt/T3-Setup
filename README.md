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
  Claude pool (Opus 5.5) → Claude. Then the Claude API credit, followed by OpenCode. OpenCode hands
  the work back as soon as anything earlier in the rotation is free again.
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
  **Model tiers:** strong models for coding and review, with lower-cost models chosen per task
  and available quota. See [OpenCode Go models](docs/OPENCODE-GO.md) and [MEMORY](docs/MEMORY.md).
  The extra **superpowers** add-on is no longer installed (it was sent with every request); existing
  installs are disabled.
- **More providers in one place.** The provider list, its order, models and rule files are in
  `providers.json`. OpenCode is a last resort and Grok Build is switched off.

Create logins and credentials on each server using the VPS guide.

![How the T3 Code setup works](docs/setup-map.png)

## Install

Follow the [VPS setup guide](docs/VPS-SETUP.md) for the Oracle VM, a separate development
account, dependencies, provider logins and remote access.

```bash
git clone https://github.com/klxpt/T3-Setup.git ~/Projects/T3-Setup
cd ~/Projects/T3-Setup
bash install.sh --no-login
bash check.sh
```

Run `bash install.sh --help` for component names, or pass only what you want to install.
For example, `bash install.sh --no-login t3code codex serena ponytail agent-usage` sets up
Codex with T3 Code and the MCP gateway. Omit `--no-login` for interactive provider login prompts.
The checks cover the installed components and expect TeamClaude accounts and Codex hook trust
when those integrations are in use.

| File | Purpose |
|---|---|
| `bin/agent-usage` and `config/providers.json` | Usage, handoff order, and global agent rules. |
| `config/t3-settings.json` | T3 provider instances, favorites, MCP servers and gateway. |
| `config/claude-settings.json` and `config/ponytail-statusline.sh` | Claude plugin defaults and Claude Max status line. The installer adds the selected proxy and handoff integrations. |
| `config/codex-hooks.json` | Appends the Codex handoff hook. Approve local hook trust in Codex. |
| `config/antigravity.json` and `config/opencode.jsonc` | Antigravity and OpenCode plugin settings. |
| `config/teamclaude.json` | Starts TeamClaude with its current non-account settings and a locally generated proxy value. |
| `systemd/` | TeamClaude service and watchdog, the limit watchdog (`agent-usage --watchdog` every 2 min: switches a thread that stopped on an uncaught usage limit to the next free provider, same thread; any other failure is retried once on the same provider, then once on the next one, then left for the owner), T3 generated unit reference, and provider PATH drop-in. |

## Everyday use

- `agent-usage`: every provider's usage and the handoff order.
- `teamclaude status`: the Claude accounts, their limits and login dates.
- `agent-usage --check <name>` (a provider's `name`): what agents run before each commit.
- `agent-usage --route <task> [--me <name>] [--not claude|gpt|gemini]`: the model for a helper or
  reviewer (plan, build, debug, review, ui, spec, tests, research, visual, small). Takes turns among
  the models that fit, so every subscription gets used; skips full providers ([routes](docs/MODEL-ROUTES.md)).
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

**Optional providers:**
- **OpenCode** is configured as `"last_resort": true` (owner, 2026-12-06): it comes after the Claude API
  credit and hands back once a subscription or the credit is free. The [VPS guide](docs/VPS-SETUP.md#5-sign-in-to-the-providers-you-installed) covers OpenCode Go and free models.
  The installer sets its T3 binary path.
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
