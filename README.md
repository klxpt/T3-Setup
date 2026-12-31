<div align="center">

# T3-Setup

**One command to rebuild a multi-agent coding server for [T3 Code](https://t3.codes).**
Claude Code, Codex, Antigravity and OpenCode share one rulebook, hand work to each other when
a usage limit nears, and pick the best-fitting model for every helper.

![Linux](https://img.shields.io/badge/Linux-Ubuntu%2024.04-E95420?logo=ubuntu&logoColor=white)
![Arch](https://img.shields.io/badge/arch-ARM64%20%7C%20x86__64-555)
![Bash](https://img.shields.io/badge/Bash-4EAA25?logo=gnubash&logoColor=white)
![Python](https://img.shields.io/badge/Python-stdlib%20only-3776AB?logo=python&logoColor=white)
![systemd](https://img.shields.io/badge/systemd-user%20services-30D475)
![Oracle Cloud](https://img.shields.io/badge/runs%20on-OCI%20Always%20Free-F80000?logo=oracle&logoColor=white)

[Features](#-features) Â· [How it works](#-how-it-works) Â· [Install](#-install) Â·
[VPS setup](#%EF%B8%8F-vps-setup-in-7-steps) Â· [Commands](#-everyday-commands) Â· [Docs](#-docs)

</div>

---

## âś¨ Features

| | Feature | What you get |
|---|---|---|
| đź”„ | **Handoffs between providers** | Near a usage limit, the agent commits, pushes, writes a continuation prompt and switches **the same T3 thread** to the next free provider. |
| đźŹŠ | **One pool of Claude accounts** | [teamclaude](https://github.com/KarpelesLab/teamclaude) puts every Claude Max/Pro account behind one local proxy and moves on at 98 %; the Anthropic API credit comes last. |
| đź§­ | **Task routing** | `agent-usage --route <task>` picks a fitting helper and takes turns across subscriptions. The `small-public` route can use free Pi/OpenRouter. |
| đź“¨ | **Dispatch** | `dispatch --route <task>` sends one bounded task to a cloud worker in a throwaway worktree: the worker sees only TASK.md, never your full context, and writes back RESULT.md. |
| đź”Ť | **Independent code review** | A reviewer from a different provider and model family checks the integrated implementation. A PR can reuse a review of its exact revision. |
| đź• | **Limit watchdog** | Every 2 min it finds threads that stopped on a usage limit nobody caught and moves them to the next free provider. |
| đź“ś | **One rulebook for every agent** | `agent-usage --install` writes the same global rules into each agent's rule file from one template. |
| đźŞ¶ | **Ponytail everywhere** | Every agent writes the smallest complete change, at level *full*. |
| đź§© | **Pick what you install** | Every component is optional; choosing companions together wires them up. Reruns keep your settings and logins. |
| đźŚŤ | **Remote from anywhere** | T3 Connect tunnel: desktop, web or phone, no public port open. |

## đź§  How it works

<img src="docs/diagrams/architecture.svg" alt="How T3-Setup fits together" width="100%">

### đź”„ The handoff rotation

At its handoff threshold, a main thread prefers the next provider below threshold. When all
main providers reach their thresholds, the current provider uses its remaining allowance.
The watchdog continues on another subscription with allowance after a hard limit. Only after
the subscriptions are exhausted does the thread use available Claude API credit, then OpenCode.
Each handoff prefers eligible Claude Code, then Codex, then the remaining subscriptions in configured order.

New main threads prefer **Claude Sonnet 5.5** at medium effort with Claude Codeâ€™s built-in
**Opus advisor**. The first fallback is **Codex GPT-5.6 Luna** at low effort and Standard speed.
An explicit project or thread choice takes precedence. Sol remains available on scoped worker routes. Automatic
routing excludes GPT-6 Luna from main threads and helpers. Agents keep the original task in scope
and check delegated work against its brief before calling it done. [Advisor workflow](docs/MODEL-ROUTES.md#bounded-advisor-calls)

<img src="docs/diagrams/rotation.svg" alt="Handoff rotation between providers" width="100%">

### đź¤ť One handoff, step by step

<img src="docs/diagrams/handoff.svg" alt="One handoff, step by step" width="100%">

### đź• The watchdogs

<img src="docs/diagrams/watchdog-main.svg" alt="Main-thread limit watchdog" width="100%">

<img src="docs/diagrams/watchdog-subagents.svg" alt="Subagent watchdog: the parent continues them" width="100%">

### đź§­ Task routing

<img src="docs/diagrams/routing.svg" alt="Task routing" width="100%">

| Work | Route | Eligible first-tier workers |
|---|---|---|
| Small, well-specified code change | `build-simple` | OpenCode Go, GPT-5.6 Luna, Gemini 4 Hydrogen |
| Ordinary feature | `build` | Sonnet 5.5, GPT-5.6 Luna, Gemini 4 Hydrogen at medium effort |
| Hard implementation | `build-hard` | Opus 5.5, GPT-6.2 Sol, Gemini 4 Neon at high effort |
| Exceptional cross-service risk or unresolved hard blocker | `build-hardest` | GPT-6.3 Astra high, explicitly selected |
| One consequential decision | `advisor` | Sol medium, then Opus medium. Claude uses its native Opus advisor. |
| Hard decision requiring a consult | `advisor-hard` | Neon or Sol high, then Opus high |

Choose a build tier from the work and its acceptance check. A full routine pool is a reason to wait or pick another eligible routine worker. For a change authored on Codex, run `agent-usage --route review --skip codex --not gpt`. For multiple authors, pass both comma-separated lists. If every independent reviewer is unavailable, the review stays open.

See the [complete route table](docs/MODEL-ROUTES.md#tasks) and the [workflow review and remaining issues](docs/WORKFLOW-REVIEW.md).

For a small fix where implementation and testing need the same context, a Sonnet 5.5 main
thread does both directly. It counts as an author when routing the independent review.
GPT-5.6 Luna coordinates by default. For milestones, each coordinator assigns one verifiable
outcome per worker and runs independent work in parallel. Use a cheap nested helper when
its work can run alongside the workerâ€™s or when conserving stronger-model allowance is worth
the delay. The original worker verifies the result and handles corrections.
Use `agent-usage --route small-public` for small tasks whose inputs and workspace can be shared.
Pi must be ready in T3. Private work uses the normal `small` route.

### đź“ś The shared rulebook

Written into every agent's rule file (`RULE` in `bin/agent-usage`):

| Rule | In short |
|---|---|
| Project files | Create any missing `CLAUDE.md`, `AGENTS.md`, `GEMINI.md` and `docs/` notes from what the repo shows. |
| New projects | Smallest stack, sketch first, SPEC and milestones, HTML mockup before UI, one milestone per branch and PR. |
| Replies | Needs-you steps first, a tiny summary, heads-ups; a model-history table at the end. |
| Token economy | No play-by-play, short output, narrow reads, warm prompt cache. |
| Model tiers | Route delegated work, including built-in helpers, spread over Claude, Codex, Antigravity and OpenCode Go; cheap models for cheap work. |
| Reviews | Skim the diff and run checks at handoff. Review the integrated code once per revision across providers and families. Record the SHA so the PR can reuse the result. |
| Away mode | Keep building without questions, log each choice; never delete, merge to main, deploy or spend. |
| Handoff | `agent-usage --check` before each commit; switch the same thread when it says HANDOFF. |

<details>
<summary>đź—şď¸Ź <b>The full setup map</b> (one picture of everything)</summary>

![How the T3 Code setup works](docs/setup-map.png)

</details>

## đźš€ Install

```bash
git clone https://github.com/klxpt/T3-Setup.git ~/Projects/T3-Setup
cd ~/Projects/T3-Setup
bash install.sh --no-login   # everything except grok; omit --no-login for login prompts
bash check.sh
```

Install only what you want: `bash install.sh --no-login t3code codex serena ponytail agent-usage`.

| Component | Sets up |
|---|---|
| `t3code` | T3 Code, its systemd user service and the provider PATH drop-in |
| `teamclaude` | Claude account pool proxy, service and watchdog, `claude` alias |
| `claude-default` Â· `claude-max` Â· `claude-pro` | The three Claude Code folders (`~/.claude*`): Opus 5.5 advisor (`advisorModel`), `Explore` subagent on Haiku |
| `codex` | Codex with GPT-5.6 Luna, low effort and Standard speed as local defaults, plus the handoff hook |
| `antigravity` | Antigravity (`agy`) and its plugin settings |
| `opencode` | OpenCode 2.x (`--opencode-go` seeds the Go handoff model) |
| `serena` | MCP bundle: Serena, Context7, grep (installs `uv`) |
| `ponytail` | Ponytail plugin in every agent |
| `agent-usage` | Usage CLI, global rules, hooks and the limit watchdog timer |
| `grok` | Grok Build, opt-in and off (needs a paid xAI plan) |

## âď¸Ź VPS setup in 7 steps

<img src="docs/diagrams/vps-steps.svg" alt="VPS setup in 7 steps" width="100%">

Full walkthrough with every command: [VPS-SETUP](docs/VPS-SETUP.md).

<details>
<summary><b>1 Â· Create an Oracle Cloud VM</b></summary>

- Make a dedicated key: `ssh-keygen -t ed25519 -a 64 -f ~/.ssh/t3-vps`.
- VCN with a public subnet; SSH (TCP 22) open **only to your IP `/32`**.
- Ubuntu 24.04 ARM, `VM.Standard.A1.Flex`: 2 OCPU / 12 GB (4 / 24 only if the console says it's free).
- Boot volume up to 200 GB (the Always Free allowance).

</details>

<details>
<summary><b>2 Â· Create the development account</b></summary>

```bash
sudo adduser dev && sudo usermod -aG sudo dev
sudo install -d -m 700 -o dev -g dev /home/dev/.ssh
sudo install -m 600 -o dev -g dev ~/.ssh/authorized_keys /home/dev/.ssh/authorized_keys
sudo loginctl enable-linger dev   # services keep running after logout
sudo systemctl set-property user.slice CPUWeight=10   # live sites beat agent builds for CPU
```

Keep OCI's iptables rules; don't add UFW on top. No public app port is needed.

</details>

<details>
<summary><b>3 Â· Prepare Ubuntu</b></summary>

- `apt upgrade`, `unattended-upgrades`, a 4 GiB swapfile if none.
- Node.js 24 with `npm config set prefix ~/.npm-global`; `uv` for Serena.
- Git identity and `gh auth login`; Docker only if your projects need it.

</details>

<details>
<summary><b>4 Â· Install the components</b></summary>

`git clone` this repo, then `bash install.sh --no-login` (or a subset) and `. ~/.profile`.

</details>

<details>
<summary><b>5 Â· Sign in to each provider</b></summary>

| Provider | Sign-in |
|---|---|
| Claude Code | `CLAUDE_CONFIG_DIR=~/.claude-max claude`, then `/login` (same for `.claude`, `.claude-pro`) |
| teamclaude | `teamclaude login --long-lived --name max` per account; `--api` for the API credit |
| Codex | `codex login --device-auth`, then trust the hooks in `/hooks` |
| Antigravity | `agy` (Google sign-in) |
| OpenCode | `opencode auth login` (free models, or paste the OpenCode Go key) |
| Context7 | Optional API key header in T3 **Settings â†’ MCP servers** |

</details>

<details>
<summary><b>6 Â· Reach T3 Code remotely</b></summary>

```bash
t3 up --connect --no-lan --headless
t3 connect status
```

Open the printed URL, enter the code, then pick the machine in the desktop app,
[app.t3.codes](https://app.t3.codes) or the mobile app.

</details>

<details>
<summary><b>7 Â· Check the rebuild</b></summary>

`bash check.sh` and `agent-usage`, then open a T3 thread with each provider and confirm it
answers and sees its MCPs. Logins, threads and pairing never leave the original host.

</details>

## âŚ¨ď¸Ź Everyday commands

| Command | Does |
|---|---|
| `agent-usage` | Every provider's usage and who takes over |
| `agent-usage --check <name>` | `OK`, or `HANDOFF` with the steps (agents run it before commits) |
| `agent-usage --route <task> [--me <provider>]` | Select a worker for a bounded task. |
| `agent-usage --route review --skip <author-providers> --not <author-families>` | Select an independent reviewer. Both comma-separated lists are required for either review route. |
| `agent-usage --watchdog [--dry-run]` | Rescue threads stopped on a usage limit (runs on a timer) |
| `agent-usage --install` | Rewrite every agent's global rules from `RULE` |
| `agent-usage --self-test` | Check the rotation and routing rules |
| `dispatch --route <task> [--base REF] [--timeout SEC] [--dry-run] [task text]` | Run a bounded task on a routed worker in a throwaway worktree; collects RESULT.md. Options after `--` (e.g. `--me`, `--skip`) go to `agent-usage --route`. |
| `dispatch --backend t3` | Default: the worker runs as a T3 thread; dispatch polls `t3 thread show` until it settles. |
| `dispatch --backend claude` | Runs `claude -p --permission-mode bypassPermissions` in the worktree, contract on stdin; the process exit is the settle. |
| `dispatch --backend codex` | Runs `codex exec --approve-for-me --add-dir <git dir> -C <worktree> -`, contract on stdin. |
| `dispatch --backend agy` | Runs `agy --dangerously-skip-permissions -p <contract>` in the worktree. |
| `bin/loop add/run/status` | Queue tasks for autonomous dispatch (queue + run records in `.dispatch/`); `loop add --title T --route R --file brief.md`, then `loop run --limit N`. |
| `strata-panel [--port N] [--url URL]` | Glanceable Strata stats panel (state, tok/s, experts, VRAM, context reuse) served at `127.0.0.1:8099`; open it in T3's Browser panel. |
| `t3-setup-gui [--port N]` | Control panel at `127.0.0.1:8100` â€” Setup/Checks/Tests/Runs/Dispatch/Stats tabs (display + run checks + live runs.jsonl view + launch dispatch + queue tasks); open it in T3's Browser panel. It works on the git checkout it is started from. `T3SETUP_GUI_BIND=0.0.0.0` lets other devices view it; the controls (checks, launches, thread sends) answer only to the machine it runs on. |
| `agent-workflow-stats` | Read T3's local history on demand and show how often main threads and workers delegated |
| `teamclaude status` | Claude accounts, their limits and login dates |
| `AGENT_USAGE_FORCE=codex agent-usage --check codex` | Test a handoff without a real limit (comma list; `api` = credit used up) |

### Measuring delegation

Run `agent-workflow-stats` whenever you want a report. T3 already records thread relationships.
The command reads that history locally. It adds no agent instructions, turn hooks or background jobs.
To keep a baseline, redirect `agent-workflow-stats --json` to a dated file outside the repository.
The snapshot contains aggregate counts and measurements and can be compared with a later report.
For example, `agent-workflow-stats --since 2026-12-01 --until 2026-12-08` selects main
threads created December 1â€“7 UTC and includes their descendants observed up to the report time.
An older thread that resumed this week stays in its original cohort.

Read each rate with its denominator. One main thread can launch several children, and one child
can launch several grandchildren. When evaluating a workflow change, compare similar work and
check completion and elapsed time alongside delegation frequency. A higher spawn rate on its
own doesn't tell you whether the work was faster or used fewer tokens. Check token coverage
before comparing counts. A worker marked complete may still have needed corrections during integration.


## Opt-in task scratch pilot

Use the local Linux tool from this repository for one noninteractive task. It creates a private
scratch directory in `/tmp` and stores its manifest beside that directory. The default report is
a dry run. The installer leaves this tool disabled for every project.

```bash
bin/task-scratch run -- bash -e -o pipefail -c 'printf "disposable fixture\n" | bin/task-scratch write fixture.txt'
bin/task-scratch clean TASK_ID
# After reviewing the output for this specific task:
bin/task-scratch clean TASK_ID --apply
```

The first output line gives the ID and scratch path. Inside the wrapped task, use
`bin/task-scratch mkdir RELATIVE_PATH` for directories and pipe disposable content to
`bin/task-scratch write RELATIVE_PATH`. Read fixtures under `$T3_TASK_SCRATCH_DIR`.
Use `bin/task-scratch keep RELATIVE_PATH` **before** sharing or linking a recorded artifact.
Keep deliverables, secrets and debugging logs outside this scratch workflow. It accepts only
artifacts created through its own commands.

`run --apply-on-success` explicitly enables automatic apply for that run. Use it after reviewing
dry runs. Wrap the whole task and propagate command failures. Failed, interrupted and still-running
tasks retain their artifacts, including detached workers carrying the task's environment or lease.
Apply uses Linux file leases and only removes directories when process use can be checked.
An unavailable lease, restricted process visibility, or unexpected contents can leave artifacts
behind. Keep the scratch tree exclusive to the task. Linux checks a pathname and deletes it in
separate operations, so other processes running as your user must leave that tree alone during apply.
Reports contain relative candidate names and reasons. Use `python3 -I tests/task_scratch.py` to test the pilot.

## âž• Adding a provider

1. Install its CLI, sign in, add ponytail if it has plugins, and enable it in T3 Code.
2. Add an entry to `~/.config/agent-usage/providers.json` and to `config/providers.json`:

   ```json
   {
     "name": "opencode",
     "app": "OpenCode",
     "usage": {"type": "none"},
     "t3": {"instanceId": "opencode", "model": "opencode/big-pickle", "options": {}},
     "rules": ["~/.config/opencode/AGENTS.md"]
   }
   ```

3. Run `agent-usage --install` and `bash check.sh`.

<details>
<summary>Entry fields</summary>

| Field | Meaning |
|---|---|
| position in the list | Order within the remaining pools after Claude Code and Codex |
| `usage.type` | `teamclaude`, `codex-log`, `agy` (+ `pool`), `opencode-go` (+ `limits`: each model's monthly $) or `none` (unknown counts as free). New readers go in `USAGE_READERS`. |
| `threshold` | Handoff point, default `0.95` |
| `last_resort` | After the API credit; hands back as soon as anything is free |
| `deep_review` | Whoever takes over deep-reviews its work (for weaker models) |
| `enabled` | `false` keeps it out of the rotation |
| `owner_choice_model` Â· `model_lookup` | A model only for owner-chosen work; where the app records its model |

</details>

## đź—‚ď¸Ź Repository

```text
bin/agent-usage        usage, handoffs, routing, watchdog and the global rule template
bin/dispatch           bounded tasks to routed cloud workers in throwaway worktrees
bin/strata-panel       glanceable Strata stats web panel (T3 Browser panel, port 8099)
bin/t3-setup-gui       control panel: setup/checks/tests/runs/dispatch/stats (T3 Browser panel, port 8100)
config/                providers, T3 settings, Claude/Codex/Antigravity/OpenCode/teamclaude templates
systemd/               teamclaude + watchdog, agent-usage watchdog timer, T3 unit and PATH drop-in
install.sh Â· check.sh  installer (additive, rerunnable) and installed-component checks
tests/setup.py         config merge regression tests
tests/dispatch.py      end-to-end dispatch tests (fake agent-usage/t3 shims, throwaway repo)
tests/e2e.py           live dispatch acceptance tester (hello + decline probes, real dispatches)
docs/                  spec, VPS guide, model routes, OpenCode Go research, handover notes
```

## âš ď¸Ź Good to know

- If teamclaude stops, every Claude session stops with it; its watchdog restarts it within a minute.
- Codex usage comes from its last session log, so it can lag after a quiet spell.
- Codex defaults fill missing keys in `$CODEX_HOME/config.toml` (usually `~/.codex/config.toml`). Use the task routes to select helpers and second opinions. [Codex usage notes](docs/MEMORY.md#codex-usage-2026-12-09)
- OpenCode Go has one shared allowance for all its models; `agent-usage` adds it up from OpenCode's local token counts at list prices. Allowed Go models: DeepSeek V4.1 Flash, GLM-5.3, GLM-5.3 Flash, Hy4 Flash, Qwen3.7 Plus, Qwen3.8 Flash, each on what it does best. As the allowance fills, the costlier ones give way to DeepSeek V4.1 Flash by themselves (from 50 % and 75 %).
- Antigravity has no hooks: it checks usage only before commits, as its rules say.
- Credentials, accounts and sessions stay on each machine; nothing secret lives in this repo.

## đź“š Docs

## ghost

`ghost.py` is an internal detection-engineering / workflow-test tool for exercising Windows
cleanup workflows. It is stdlib-only and includes an isolated `--self-test` fixture mode.
## locker

`locker.py --self-test` is an internal detection-engineering / workflow-test tool. It runs a
fully reversible locker workflow only against synthetic temporary fixtures; real target-directory
encryption is intentionally disabled.

| Doc | For |
|---|---|
| [VPS-SETUP](docs/VPS-SETUP.md) | Rebuilding the server, command by command |
| [MODEL-ROUTES](docs/MODEL-ROUTES.md) | Which model does which task, and why |
| [OPENCODE-GO](docs/OPENCODE-GO.md) | OpenCode Go models, limits and picks |
| [SPEC](docs/SPEC.md) Â· [HANDOVER](docs/HANDOVER.md) Â· [PROGRESS](docs/PROGRESS.md) | Scope, current state, decisions |
| [RESTART](docs/RESTART.md) Â· [MEMORY](docs/MEMORY.md) | Restarting services; gotchas |
| [LINUX-MODEL-REUSE](docs/LINUX-MODEL-REUSE.md) | Reuse the Strata model on CachyOS, no re-download |


