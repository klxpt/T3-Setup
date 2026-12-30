# T3-Setup dependency audit: what breaks if the control plane becomes OpenChamber

Audit date: 2026-12-30. Repo: `T3-Setup` (`~/Projects/T3-Setup` / this worktree). Read-only audit of
the repo plus user-level config; only this file was written. Question: what breaks when the owner
drives agents through **OpenChamber** (OpenCode-focused GUI/control plane) instead of **T3 Code**?

Verdict in one line: `agent-usage`, `dispatch`, the watchdogs and `agent-workflow-stats` are
*T3-native by design* — the `t3` CLI is their only handle on threads, models and delegation —
while the installers, `mem-watchdog`, `task-scratch` and the CLIs (claude/codex/antigravity/serena)
are T3-soft or T3-free. The OpenCode side already exists (Go spend reader, `opencode.db`,
`~/.config/opencode`), but has **no equivalent** of T3's thread orchestration (`delegate_task`,
`t3_thread_configure`, statev2.sqlite).

---

## 1. Component table

T3-hard = calls the `t3` binary or T3-specific data/files, or only makes sense inside T3.
T3-soft = T3-aware but degrades gracefully (skips, gates, or has a non-T3 path).
T3-free = no T3 dependency.

| Component | Purpose | T3 touchpoints (file:line) | Verdict |
|---|---|---|---|
| `bin/agent-usage` | Usage/routing/limits for Claude, Codex, Antigravity, OpenCode (+Pi); `--route` task router; `--install` writes global rules into AGENTS.md/CLAUDE.md; `--watchdog` switches stuck threads | Every provider entry carries a `t3` map `{instanceId, model, options}` (`bin/agent-usage:83,87`); `_t3_bin()`/`_t3()` shell out to `t3 thread … --json` (`:519`, `:518-523`); handoff prompt tells a thread to `orchestrator_capabilities` → async `delegate_task` → `t3_thread_wait`/`t3_thread_configure`/`t3_thread_send` (`:380-397`); `pick_helper`/`takeover` choose the next T3 thread target (`:305-321, 724-737`); watchdog polls `t3 list`/`t3 show`, kills/starts threads with `t3 thread start --provider … --model …` (`:790-805, 810-868`); Pi free model checks `~/.t3/caches/pi.json` under `T3CODE_HOME` (`:563-573`); self-test fixtures embed `"t3"` maps (`:1353-1359, 1543-1625`); embedded AGENTS.md rules reference T3 sections ("T3 Code setup" `:1199-1204`, routing/delegate_task guidance `:1078-1090`); OpenCode spend already read natively from `~/.local/share/opencode/opencode.db` + `~/.cache/opencode/models.json` (`:227-228`) | **T3-hard** (core tool). OpenCode spend path is T3-free; everything thread/delegate/handoff is T3 CLI |
| `bin/dispatch` | Worktree + TASK.md/RESULT.md contract; picks a provider via `agent-usage --route`, spawns a **T3 thread** in the worktree, polls `t3 thread show` until settled, prints RESULT.md | `t3 thread start/show --json` is the entire spawn+poll loop (`bin/dispatch:23` poll comment, `:26` cd-pin workaround comment for `worktreePath` null bug, `:111` poll check); contract pins the thread's cwd because `t3 thread start <path>` leaves `worktreePath` null | **T3-hard** (spawn/poll = t3 CLI). Worktree/TASK.md/RESULT.md mechanics are plain git and portable |
| `bin/agent-workflow-stats` | Delegation stats (roots, children, tokens, durations) from T3's orchestration DB | `DB = $T3CODE_HOME/userdata/statev2.sqlite`, mode=ro (`bin/agent-workflow-stats:23,75`); tables `orchestration_v2_projection_threads/_subagents/_provider_turns` (`:4`, `tests/workflow_stats.py:17-20`) | **T3-hard** — pure T3 data. No OpenCode equivalent (OpenCode has no projection DB of this shape) |
| `bin/strata-panel` | Web stats panel (127.0.0.1:8099), meant to be opened in T3's Browser panel | Consumes agent-usage/workflow-stats output; the "open in T3 Browser panel" is the only T3 tie (docs) | **T3-soft** — plain HTTP server; any browser works |
| `bin/mem-watchdog` | Tiered RAM/swap/tmp watchdog; kills orphaned helper processes | `PROTECTED` includes `t3`/`t3code` (`bin/mem-watchdog:34`); cleaner unit named `t3-tmp-clean.service` (`:25`); tmp rules include `opencode` dirs (`:28`); `t3_running()` gates `--if-t3-running` via tasklist/pgrep (`:844-861`); Windows watchdog tasks always pass `--if-t3-running` (`windows/register-tasks.ps1:78,85,93`) | **T3-soft** — logic is OS-level; only the *gate* (`t3_running`) and names are T3. Under OpenChamber the gate must become an OpenChamber/opencode process check or the scheduled tasks idle forever |
| `bin/task-scratch` | Opt-in safe scratch cleanup for one task (Linux only) | Naming only: `t3-setup-scratch-*`, `T3_TASK_SCRATCH_ID`, `T3_TASK_SCRATCH_DIR` (`bin/task-scratch:24-25,373-375`) | **T3-free** (labels only) |
| `config/setup.py` | Settings templates for Claude/Codex/Antigravity/OpenCode/TeamClaude/**T3**/providers | `t3()` writes `~/.t3/userdata/settings.json` — providerInstances, favorites, defaultModelSelection, mcpServers (`config/setup.py:89-93`); `providers()` writes `~/.config/agent-usage/providers.json` (`:136-140`); `opencode()` writes the OpenCode config | T3-hard only for the `t3` subcommand; rest T3-free |
| `config/t3-settings.json` | T3 settings template (instances, favorites, default model, MCP: serena etc.) | It *is* the T3 config | **T3-hard** (template) |
| `config/providers.json` | agent-usage provider registry | Per-provider `"t3": {instanceId, model, options}` keys | **T3-hard** shape; the `usage` sources (claude-log, codex-log, agy, opencode.db) are mostly provider-side, not T3 |
| `config/opencode.jsonc` | OpenCode config template (ponytail plugin only) | none | T3-free |
| `install.sh` / `install.ps1` | Component installer (t3code, teamclaude, claude×3, codex, antigravity, opencode, serena, ponytail, agent-usage, grok) | `T3_HOME="${T3CODE_HOME:-$HOME/.t3}"` (`install.sh:9`); t3 installer + OpenCode ≥2.0.18 requirement (`:94,97-98`); agent-usage installs 4 tools + units (`:102-127`); watchdog units only when `t3code` selected (`:144-150`); `settings t3 probe/write` + t3code systemd drop-in + `t3 service install` (`:174-205`); opencode login (`:230`), opencode ponytail (`:257`) | **T3-hard as a whole**, but component-selectable: `./install.sh opencode agent-usage` works without t3code |
| `check.sh` / `check.ps1` | Post-install verification | `$T3Home`, `settings.json` checks, `t3code`→`t3` binary check, t3code systemd/`providerInstances` checks, watchdog tasks gated on `Test-Installed 't3code' 't3'`, "OpenCode ≥2.0.18 (T3 needs it)" (`check.ps1:23-24,218-220,418-434,466-498`) | T3-soft — skips sections when t3 missing, but most T3 blocks go unverified/skipped |
| `windows/register-tasks.ps1` | Scheduled-task watchdogs on Windows | All tasks pass `--if-t3-running` (`:9,78,85,93`); agent-usage-watchdog gated by `-IncludeT3Watchdog` (`:89-96`) | **T3-soft** — every task is dead weight when no T3 process runs (that's the point of the gate) |
| `systemd/t3code.service` (+ `t3code-path.conf`) | Reference unit for the T3 Code server (`~/.t3/runtime/.../t3 __service-launcher`) | It is the T3 service; installed via `t3 service install` | **T3-hard** |
| `systemd/agent-usage-watchdog.{service,timer}` | `agent-usage --watchdog` every 2 min, `After=t3code.service` | Runs the T3 thread-switching watchdog | **T3-hard** in purpose (T3-soft install: only when t3code selected) |
| `systemd/t3-tmp-clean.{service,timer}`, `mem-watchdog.{service,timer}` | Cleaner + watchdog timers | Name `t3-tmp-clean`; Windows gate `--if-t3-running` | T3-soft |
| `systemd/teamclaude*` | TeamClaude proxy + its watchdog | none | T3-free |
| `tests/dispatch.py` | Offline dispatch test with fake `t3`/`agent-usage` shims | Fakes the t3 CLI argv (`tests/dispatch.py:28-68`), SETTLED_FALSE thread JSON (`:25-26`) | Test mirrors dispatch's T3 coupling |
| `tests/e2e.py` | Live dispatch acceptance (real threads) | Runs real `dispatch` → real T3 threads | **T3-hard** (live) |
| `tests/workflow_stats.py` | Fixture tests for stats | Builds fake `orchestration_v2_projection_*` tables (`:14-40`) | Pure sqlite fixture — passes anywhere |
| `tests/setup.py`, `tests/route_cli.py` | Template/routing tests | `route_cli.py` exercises `--route` (whose targets are T3 threads) | Fixture-level |
| Docs (`CLAUDE.md`, `docs/PLAN.md`, `HANDOVER.md`, `MEMORY.md`, `PROGRESS.md`, `SPEC.md`) | Workflow rules & history | T3 quirks catalogued: `t3 thread start <path>` `worktreePath` null → cd-pin; only `t3_thread_configure` changes a thread's model (no CLI); OpenCode ≥2.0.18; `t3 up --connect --no-lan --headless`; strata-panel in T3 Browser; Context7 key via T3 Settings→MCP; config at `~/.t3/userdata/settings.json` | Knowledge base (no runtime breakage, but the rules encode T3 workflows) |

### User-level state checked (read-only)

- `C:\Users\0klxpt0\.config\opencode\`: `opencode.json` (1.9 KB — `model: strata/qwen4-35b-a3b-ad-uncensored-iq3_s`, `providers: [strata]`, compaction auto/buffer, share disabled), `opencode.jsonc` (308 B), lean `AGENTS.md` (1.7 KB, backup `AGENTS.md.full.bak` 35 KB), `service.json`, plus `.bak` files. **No MCP servers defined here** — the T3 side carries them (below). Regeneration risk: `agent-usage --install` writes these rule files; a lean hand-edited AGENTS.md can be overwritten.
- `C:\Users\0klxpt0\.t3\userdata\settings.json`: keys `providerInstances, favorites, defaultModelSelection, providerModelPreferences, mcpServers, mcpGatewayEnabled, idleCompaction, …`; MCP servers: **blender, context7, grep, serena, unreal**; provider instances: **antigravity, claudeAgent, claude_pro, codex, opencode, pi**. None of this is in OpenCode's user config yet.
- `C:\Users\0klxpt0\.claude\skills\`: exists, 19 dirs incl. `synced/` (19 total recursive at depth 2). Claude-side only; T3-independent.

---

## 2. T3 feature inventory (what the repo actually uses T3 Code for)

1. **Thread spawning/selection** — `t3 thread start --provider <instanceId> --model <m> --option k v --title … --json`, `t3 thread show <id> --json`, `t3 list`. Used by `dispatch` (spawn+poll) and `agent-usage --watchdog` (scan + restart) (`bin/agent-usage:866-868`, `bin/dispatch:23,111`).
2. **Provider instances & model routing** — every agent-usage provider maps to a T3 `providerInstances` entry + model (`providers.json` `t3` key; live: antigravity, claudeAgent, claude_pro, codex, opencode, pi). `--route` prints a T3 instance/model; `takeover`/`pick_helper` pick the next one.
3. **Mid-thread model switch** — only via the `t3_thread_configure` MCP tool; there is **no CLI** for it (documented T3 quirk). Handoff protocol: `orchestrator_capabilities` → async `delegate_task` → child does `t3_thread_wait` + `t3_thread_configure` + `t3_thread_send` (`bin/agent-usage:380-397`).
4. **Delegation/orchestration** — `delegate_task` (async, roles), subagent projection, `orchestrator_capabilities`; observed by `agent-workflow-stats` through `statev2.sqlite` tables `orchestration_v2_projection_{threads,subagents,provider_turns}`.
5. **Settings plane** — `~/.t3/userdata/settings.json` (instances, favorites, default model, MCP servers), managed by `config/setup.py t3 probe|write`; MCP servers (serena, context7, grep, blender, unreal) configured *in T3*, not in OpenCode's own config.
6. **Service/runtime** — `t3 service install` generates the systemd unit; `T3CODE_HOME`; `t3 up --connect --no-lan --headless`; requires OpenCode ≥ 2.0.18 underneath.
7. **UI conveniences** — Browser panel (strata-panel at 127.0.0.1:8099), thread titles, Pi free-model cache at `~/.t3/caches/pi.json`.
8. **Worktree binding bug surface** — `t3 thread start <path>` leaves `worktreePath` null; dispatch works around it with the contract cd-pin (`bin/dispatch:26`).

---

## 3. Migration risk, ranked

1. **`bin/agent-usage` watchdog + handoff (highest risk, most code).** `--watchdog`, `takeover`, `pick_helper`, the whole `delegate_task`/`t3_thread_*` protocol and the `t3` maps in `providers.json` exist only because T3 exposes threads via CLI + MCP. OpenChamber/OpenCode has no documented CLI equivalent of "switch a running thread's provider/model in place" or "list threads stopped on a limit". *Impact: the flagship auto-switch feature is dead on arrival.* Risk mitigation: OpenCode has a server API (`opencode serve` + HTTP); the watchdog could be rewritten against it — but that's new code, not a config change.
2. **`bin/dispatch` spawn/poll loop.** The worktree/TASK.md/RESULT.md skeleton is portable git, but spawn = `t3 thread start` and poll = `t3 thread show` settled/`pendingBackgroundTasks`. *Impact: every `--route`-driven dispatch fails.* OpenChamber would need its own "start agent in worktree, report status" API; today's substitute is `opencode run`-style non-interactive sessions (fresh context each time — different semantics from a pinned T3 thread).
3. **`agent-workflow-stats` (+ its test).** Reads T3's `statev2.sqlite` projections. OpenCode's `opencode.db` stores sessions/messages, but **not** an orchestration projection with subagent lineage. *Impact: stats silently become uncomputable.* Only fix: keep T3 around for history, or accept loss.
4. **Windows `--if-t3-running` gates (`register-tasks.ps1`, `mem-watchdog.t3_running`).** If T3 stops running, mem-watchdog, t3-tmp-clean and agent-usage-watchdog scheduled tasks exit 0 immediately — *the whole Windows watchdog stack silently idles.* This is a silent failure, not a crash: fix = point `t3_running()` at an OpenChamber/OpenCode process name, or drop the gate.
5. **providers.json schema.** Every provider entry requires a `t3` key (self-test asserts it, `pick_helper`/`claude_alias` index it hard: `bin/agent-usage:83,87,634-639`). Removing T3 without editing the schema risks KeyErrors. *Impact: mechanical but repo-wide.*
6. **Settings plane split.** Live MCP servers (serena, context7, grep, blender, unreal), favorites and default-model live in `~/.t3/userdata/settings.json`; `~/.config/opencode/opencode.json` has only the model + strata provider. *Impact: switching control planes loses the MCP servers unless they're re-declared in OpenCode's own config.*
7. **Installers/checkers (low risk, mostly cosmetic).** `install.sh` t3code block, `check.ps1` T3 sections, `t3code.service`, watchdog units — all skip/gate on t3 presence, but `install.sh` defaults to installing `t3code` and the agent-usage watchdog units only install `if selected t3code`. `--install`'s generated AGENTS.md embeds T3 rules ("T3 Code setup", delegate_task routing guidance) that become stale guidance.
8. **Tests.** `tests/dispatch.py` and `tests/e2e.py` fake/drive the t3 CLI; they break (expectedly) with dispatch. `tests/workflow_stats.py` keeps passing on fixtures but describes dead data.
9. **Strata-panel / Pi (lowest).** strata-panel is just HTTP (open it in any browser); `pi_ready()` reads `~/.t3/caches/pi.json` — becomes permanently False once T3 is gone (free-model routing quietly disappears).
10. **Docs/rules drift.** CLAUDE.md, HANDOVER, MEMORY and the embedded AGENTS.md template encode T3 workflows (cd-pin, `t3_thread_configure`-only model switch, Browser panel). No runtime breakage; misleading guidance for future agents.

---

## 4. OpenCode-side equivalents (what already exists, what's missing)

**Already there:**
- **Spend/usage for OpenCode**: agent-usage already reads `~/.local/share/opencode/opencode.db` (`session_message`, `bin/agent-usage:227`) + `~/.cache/opencode/models.json` pricing (`:228`) — the `oc` provider with `usage: {type: "none"}` and Go handoff model (`--opencode-go` in install.sh:18,37-43).
- **User config**: `~/.config/opencode/opencode.json` + `AGENTS.md` (lean rules, generated by `agent-usage --install`); `config/opencode.jsonc` template (ponytail plugin) already installed by `settings opencode`.
- **Headless/server mode**: `opencode serve` / `opencode acp` (mem-watchdog already recognises them as helper processes, `bin/mem-watchdog:369`), `opencode run` for non-interactive tasks; OpenChamber is described as the GUI/control plane over this server.
- **Subagents**: OpenCode has agents/task delegation natively (this very session runs through it), but lineage is not stored in a queryable projection DB — no `statev2.sqlite` analogue found.

**Missing vs T3 (the real migration gaps):**
| T3 capability | OpenCode/OpenChamber status |
|---|---|
| `t3 thread start/show/list --json` with provider+model flags | OpenCode server API exists; **no CLI JSON contract** matching dispatch's poll loop — dispatch would need an adapter |
| `t3_thread_configure` mid-thread model switch (MCP-only) | No known equivalent — biggest single gap for the watchdog/handoff protocol |
| `delegate_task` + `t3_thread_wait`/`t3_thread_send` async handoff | OpenChamber control plane may expose session control; **unverified** — this is the thing to probe first |
| `statev2.sqlite` orchestration projections | None — workflow stats would be lost or need OpenChamber-side data |
| T3 settings plane (providerInstances, favorites, defaultModelSelection, MCP servers) | OpenCode's own `opencode.json` (agents/models) + MCP config; **serena/context7/grep/blender/unreal must be re-declared there** |
| `t3 service install` systemd unit | OpenChamber/opencode serve has no unit in this repo yet |
| `t3_running()` process gate | Replace with an OpenChamber/opencode process name (one-line change in `bin/agent-usage:790-805` and `bin/mem-watchdog:844-861`) |
| Browser panel for strata-panel | OpenChamber browser pane or any browser on 127.0.0.1:8099 |

**Suggested probe order** (smallest → biggest): (1) does OpenChamber expose a session/thread list + start-with-model API over HTTP? (2) can it switch a running session's model? (3) does it persist subagent lineage anywhere queryable? Answers to 1–2 decide whether agent-usage/dispatch can be adapted vs replaced; 3 decides whether workflow-stats is salvageable.

---

*Sources: bin/{agent-usage, dispatch, agent-workflow-stats, strata-panel, mem-watchdog, task-scratch}, config/{setup.py, providers.json, t3-settings.json, opencode.jsonc}, install.sh/ps1, check.sh/ps1, windows/register-tasks.ps1, systemd/*, tests/*, docs/*, `~/.config/opencode/*`, `~/.t3/userdata/settings.json`, `~/.claude/skills/*`.*