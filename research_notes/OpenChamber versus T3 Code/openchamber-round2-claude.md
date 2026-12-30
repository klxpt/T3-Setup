# OpenChamber round 2: harness support, pros and cons, migration cost (Claude, 2026-12-30)

Scope: this note adds to `openchamber-dossier.md` and `t3code-dossier.md` and does not repeat them.
Versions at the time of writing: OpenChamber **v2.12.1** (2026-12-26, latest release per the GitHub API), bundled OpenCode 2.6.7.
Where a citation points at a source file, the file is on `main` @ 2026-12-30 unless a tag is named.
**[V]** = verified against a primary source, **[I]** = my inference, **[C]** = community or vendor-marketing claim I did not check.

---

## Takeaway

1. **Harnesses: the owner is right about subscriptions and wrong about harnesses.** OpenChamber has exactly one
   agent runtime, OpenCode. The maintainer restated this on 2026-12-25: "OpenCode is the only agent runtime in OpenChamber."
   Inside that runtime you *can* use a Claude Pro/Max login (OpenCode's built-in `claude-agent` provider drives your
   local `claude` binary through the Agent SDK), a ChatGPT/Codex subscription (OpenCode's built-in ChatGPT sign-in),
   Copilot, OpenCode Go, Cursor (through an OpenChamber-made OpenCode plugin) and any OpenAI-compatible endpoint
   (Strata). Claude Code and Codex CLI do **not** run as harnesses: their own config, hooks, skills, CLAUDE.md,
   subagents and auto mode are dropped, and OpenCode's tools, permissions, compaction and subagents run instead.
   Antigravity has **no supported path**: closed as not planned on 2026-11-27. A third-party OpenCode plugin can call `agy` as a tool, with ToS risk.
2. **The prior dossier was wrong on automation.** OpenChamber ships a scriptable session CLI:
   `openchamber session create|send|fork|list|status|messages` with `--worktree --model --agent --goal --wait --json`, plus full
   `openchamber schedule` CRUD. It has been in releases since at least v2.8.0 (2026-11-22). Both sit on an authenticated
   `POST /api/openchamber/control`, and under that is OpenCode's own documented HTTP API (217 operations, `session.create`
   with `parentID`, async `prompt`, `wait`). `bin/dispatch` can be ported, so this is not a blocker.
3. **The real migration cost is not the app. It is the rule corpus and tooling built around T3 tools**
   (`delegate_task`, `t3_thread_*`, `orchestrator_capabilities`, `link_pull_request`, T3 `instanceId`s in `agent-usage`,
   the T3-Setup installers), plus **losing native Codex CLI and Antigravity workers and Claude Code's own feature set**.
   Estimate for a full switch: **about 8–16 working days** of focused effort, or **3–5 weeks of wall-clock time** at the owner's
   usual pace. A hybrid trial costs **about 1–1.5 days** and is the recommended next step.

---

## Prior claims, corrected

| Prior claim (source) | Status now | Evidence |
|---|---|---|
| "OpenCode-only; Claude Code via Claude Agent SDK is the sole second harness" (openchamber-dossier §Architecture) | **Half right.** OpenCode is the *only* runtime. Claude Agent is not a second harness: it is an OpenCode model provider that uses the `claude` binary as the model backend, and OpenCode owns the agent loop. | Maintainer in #8725 (2026-12-25) [V]; OpenCode PR #58782 and its spec [V] |
| "Codex/Antigravity have no native equivalent" (same) | **Codex: wrong as stated.** Codex *subscription models* work through OpenCode's ChatGPT sign-in, and OpenChamber shows Codex limits. **Codex CLI harness: still correct**, there is none. **Antigravity: correct**, there is no path. | OpenChamber changelog 2.7.0, 2.8.2, 2.10.0 [V]; #6239 closed as not planned [V]; #2010 (ACP) closed as not planned [V] |
| "No documented REST/HTTP API for starting sessions" (openchamber-dossier, Features gap) | **Wrong.** There is a session CLI with `--wait/--json`, a control HTTP endpoint, and OpenCode's OpenAPI. It is documented in the repo's developer docs, not on docs.openchamber.dev. | `packages/web/bin/lib/DOCUMENTATION.md`, `cli-control.ts` [V]; opencode.ai/docs/server [V] |
| "Orchestration not deeply verified, only schedules/loops" (t3code-dossier §10 gaps) | **OpenChamber has real orchestration:** Leads (lead wakes on child finish or fail), Workflows (JS scripts, ≤8 concurrent, ≤200 agents per run, triggers), the Agent Control Tool (create, follow, fork, worktree sessions, remote nodes), squads. | docs.openchamber.dev/workflows, /leads, /agent-control-tool [V] |
| "T3: local models out of scope" (t3code-dossier §5) | Unchanged, but moot: the owner already runs Strata through the OpenCode provider config (`~/.config/opencode/opencode.json` holds the `8080` endpoint). | local file grep [V] |

---

## 1. Harness support, verified

### Findings (cited)

- **One runtime, by policy.** On #8725 ("Run Cursor CLI agent sessions", closed as not planned on 2026-12-25), btriapitsyn wrote: "OpenCode is the
  only agent runtime in OpenChamber. A second one would double every part of how sessions work, and with OpenCode 2.x
  there's nothing to gain from it." [V] — https://github.com/openchamber/openchamber/issues/8725
- On **Antigravity**, #6239 was closed as not planned on 2026-11-27, with a community PR #6240 declined: "OpenCode stays the only agent runtime …
  I won't add a separate `agy` process or an ACP chat next to it", and the maintainer also cited Antigravity ToS suspension risk.
  One commenter (2026-12-01) says Google revised Antigravity ToS §6 to allow calling unmodified `agy` headless; I did not
  verify this [C]. — https://github.com/openchamber/openchamber/issues/6239
- **ACP** (which would bring Codex through `codex-acp`, Pi and others): #2010 was closed as not planned on 2026-10-05 [V]. — https://github.com/openchamber/openchamber/issues/2010
- **Claude (`claude-agent`)** is an OpenCode core provider, added in OpenCode **2.2.3** (PR #58782, merged 2026-10-30) [V].
  OpenChamber docs: "In Settings → Providers, connect Claude Agent (`claude-agent`) using your Claude Code login … No plugin is required" [V].
  The older `@openchamber/opencode-claude` plugin is archived (openchamber-dossier). According to the spec (Tarquinen fork,
  `specs/v2/claude-agent-provider.md`) [V]:
  - Claude gets Claude Code's base prompt, plus the OpenCode agent's prompt and "opencode's instructions: AGENTS.md files, skills, MCP instructions".
  - Every tool call is held and executed by OpenCode "including permission prompts … there is also only one permission system". Claude's plan mode is not used.
  - **Not used:** "Settings files in `~/.claude` and the project's `.claude` folder, CLAUDE.md files, hooks, MCP servers and
    skills", auto memory, tool search, cloud sessions, `/teleport`, scheduled tasks, agent teams, **auto mode, ultracode**, bundled skills (`/simplify`, `/verify`).
  - OpenCode's compaction and subagents are used instead of Claude Code's. One long-lived `claude` process runs per session and stops after 5 minutes idle.
  - `CLAUDE_CODE_EFFORT_LEVEL` and `MCP_TOOL_TIMEOUT` are cleared. On Windows the SDK download adds about 270 MB.
- **Subscription-policy caveat** (from secondary coverage of the spec and PR): Anthropic's Agent SDK docs say third parties may not offer
  claude.ai login "unless previously approved". The PR author claims approval, and Anthropic has said nothing public. Usage
  draws from the same subscription limits, and the spec notes reports that SDK and `claude -p` use "get less usage" [C, secondary source]. —
  https://automater.ai/news/opencode-2-2-3-claude-agent-provider-claude-code-login/ , https://cellcog.ai/blog/opencode-claude-subscription/
- **Codex.** OpenCode has had built-in ChatGPT Plus/Pro sign-in since v1.1.11 (2026-01-10) [C, multiple secondary sources].
  OpenChamber changelog [V]: 2.7.0 (2026-11-08) "Codex shows numbers when OpenChamber signed in with ChatGPT and the Codex CLI is
  signed in"; 2.8.2 (2026-11-30) account and fallback-model switching on ChatGPT and OpenCode Go limits; 2.10.0 (2026-12-11) "ChatGPT
  sign-in no longer ends with 'fetch failed'" and "Work Status lists your unused Claude and Codex limit resets". Issue #8702 (open)
  shows that Codex *usage* reads the Codex CLI's `$CODEX_HOME/auth.json`, and that multiple Codex homes are awkward [V].
- **Cursor**: there is an OpenChamber-maintained OpenCode plugin `openchamber/opencode-cursor` (PKCE login, tokens in OpenCode
  `auth.json`) [V repo exists]. Changelog 2.12.1 says "Cursor shows the reset time" [V]. The Cursor *CLI* runtime is not planned (#8725) [V].
- **Copilot, Z.ai, Zhipu, Mistral, OpenCode Go** appear as usage and quota providers in changelog 2.8.1 and in issues [V]. **Antigravity/Google
  quota cards were removed** in 2.8.1 (2026-11-26) [V].
- **Custom OpenAI-compatible** (Strata): first-class. However, "Custom providers require an API key or `{env:VAR_NAME}` before they
  show as fully connected", so a local endpoint needs a dummy key [V]. — https://docs.openchamber.dev/providers/

### Per-harness matrix (what works vs what is second class)

| Owner's worker | In OpenChamber | Threads/sessions | Diffs, worktrees | Permissions | Models | Second class / lost |
|---|---|---|---|---|---|---|
| **OpenCode** (Go, free, Strata) | Native runtime | ✅ full | ✅ | ✅ OpenCode modes + Safety Net | ✅ any provider | nothing; this is the primary path |
| **Claude Code** (claudeAgent + claude_pro) | `claude-agent` *model provider* inside OpenCode | ✅ (OpenCode session) | ✅ (OpenCode tools) | OpenCode's, not Claude's | Claude models on your Claude login | **CLAUDE.md, `~/.claude*` settings, hooks, Claude Code's own skill and MCP loaders, auto mode, ultracode, agent teams, advisor (`advisorModel`), Claude Code subagents.** Skills and MCP still reach Claude, but through OpenCode. A second account (claude_pro) has no documented support [gap]. Agent SDK ToS grey zone. |
| **Codex CLI** | Codex *models* through OpenCode's ChatGPT sign-in | ✅ | ✅ | OpenCode's | GPT/Codex models on your ChatGPT plan | Codex CLI harness behaviour, `codex-defaults.toml`, `codex-hooks.json`, Codex's own sandbox. Multiple Codex homes are awkward (#8702). |
| **Antigravity (agy)** | **no supported path** | ❌ | ❌ | ❌ | Gemini only via API key | The whole worker is lost. A third-party OpenCode plugin can call `agy` as a tool, with ToS risk; the maintainer declined built-in support. |
| **Cursor** (not in the owner's stack) | OpenCode plugin (models only) | ✅ | ✅ | OpenCode's | Cursor models | Cursor CLI agent |

For contrast, T3 Code runs each of these as its **real CLI harness** with its own config. That is exactly what the owner's rules
rely on (`advisorModel: opus`, Codex hooks, `agy acp`). [V t3code-dossier; I for the impact]

---

## 2. Pros and cons for *this* owner

### Pros (OpenChamber)

- **Scripted dispatch exists** [V]. `openchamber session create --directory … --worktree … --model provider/id --agent … --prompt … --wait --json`,
  `session send/fork/list/status/messages`, and `schedule create/update/run/enable/disable --target-session`.
  `--wait` exits non-zero when the session waits on the user, and worktree provisioning gets a 6-minute window.
  This is close to `t3 thread start --wait --json`. Under it sit the control endpoint and OpenCode's OpenAPI (`session.create` with
  `parentID` gives native child-session lineage). — `packages/web/bin/lib/DOCUMENTATION.md` (in tag v2.8.0 and later), https://opencode.ai/docs/server/
- **Native orchestration that overlaps the owner's custom work** [V]:
  - Workflows are JS files in `.openchamber/workflows/<name>.js` using `phase/agent/step/ask`, with up to 8 agents in parallel and up to 200 per run.
    They can start from a schedule, a PR event or a webhook, can run on other machines, and report back into the session. This maps almost one-to-one onto the
    owner's `bin/loop` and `tests/workflow.py` and onto Claude Code's Workflow tool.
  - Leads wake on a child finishing or failing, can wait on a script condition without spending model calls, and run squads.
  - Session Goals use an independent auditor.
  - Multi-run sends one prompt to up to 5 models, with Fusion.
- **Strata is first class**: a custom OpenAI-compatible provider with reasoning levels and env-var keys. It already lives in the owner's OpenCode config. [V]
- **Usage and quotas built in** for Claude 5h/7d, Codex, Copilot, OpenCode Go and others, including limit failover to another account or fallback
  model (2.8.2) [V]. This partly duplicates `agent-usage`'s quota reading.
- **Stats data is open**: OpenCode's `opencode.db` (`session_message`, which `agent-usage` already reads for Go spend) plus OpenChamber's
  daily rollup `usage-history.json` through `GET /api/usage-history`, with rows per day, project and model: sessions, subagents, prompts,
  tokens and cost [V, `usage-history/DOCUMENTATION.md`]. This is a smaller, cleaner source than a ~950 MB `statev2.sqlite` [I].
- **Headless on both OSes**: `openchamber startup enable --api-only --host … --ui-password …` registers with systemd `--user` on Linux and
  Task Scheduler on Windows. It can share one `opencode serve --service` with the CLI and TUI (OpenCode ≥ 2.2.4) [V]. The owner has
  `~/.config/opencode/service.json`, so the shared service has been started at least once [I].
- **Phone and remote access**: QR pairing, Private Relay, tunnels, Machines and moving sessions between machines; iOS TestFlight and Android APK beta [V openchamber-dossier].
- **MCP and skills port easily**: MCP servers are saved in OpenCode config (local command plus env, or remote URL plus headers), personal or project scope [V].
  OpenCode discovers skills in `~/.claude/skills`, `~/.agents/skills`, `.claude/skills`, `.agents/skills` and `.opencode/skills`, using SKILL.md
  with an optional `description` [V opencode.ai/docs/skills]. AGENTS.md goes into Claude's prompt too [V spec]. A `~/.config/opencode/AGENTS.md` already exists [V local].
- **Issue throughput is high**: 939 issues opened and 834 closed in December 2026, so the backlog still grew by about 105. An `openchamber-bot` triages most issues down to the file and line [V gh].

### Cons (OpenChamber)

- **Loses three of the owner's four cloud worker types as harnesses**: Claude Code and Codex become models inside OpenCode, and Antigravity
  disappears. The routing design (provider *families* for cross-model review, `--skip/--not` author exclusion) still works at the
  model level, but **"Claude Code with advisor Opus", Codex hooks and the Antigravity/Gemini subscription pool are gone** [V/I].
- **Claude subscription through the Agent SDK has policy risk** (Anthropic's SDK terms; reports of lower effective usage) [C].
- **Second Claude account (claude_pro)**: no evidence that `claude-agent` supports two logins at once [gap].
- **The automation surface is newer and less documented than T3's.** It is described in repo developer docs rather than user docs. `session messages`
  returns **text parts only**, with tool calls and reasoning dropped by design (#8259) [V]. That is harmless for `bin/dispatch`, because
  RESULT.md is a file [I]. The desktop-managed server uses a **changing port and password**, so scripting should target a fixed
  `startup enable --port` or shared-service instance [V docs; I for the fix]. Whether the CLI auto-discovers the desktop instance was not tested.
- **No MCP orchestration server for external agents** like T3's `t3-code` MCP. The Agent Control Tool exists only *inside* OpenChamber-managed
  sessions, "not available on a remote OpenCode server or inside the VS Code extension" [V]. Claude Code or Codex running *outside* can't steer it,
  except through the CLI [I].
- **Single maintainer**: btriapitsyn has 6,691 commits against 771 for the next contributor [V]. The project announces nightly builds with "expect rough edges" and ships about one release a day [V dossier].
- **Backlog**: 775 open issues, 139 open `bug`-labelled issues, 12 open issues with "windows" in the title [V gh, 2026-12-30]. Windows examples:
  - #7835: the main process disappears while agents run on 2.8.1, a recurrence of #4862
  - #9734: a quick worktree takes about 71 s extra after checkout
  - #8250: Smart App Control blocks OpenChamber
  - #9861: detached extension processes lock the install directory and block updates

  OpenChamber's own docs say that on Windows some plugins "cannot open the same database in two processes" [V].
- **Workflow and Lead features are UI-first and fast-moving**: renamed and moved UI, and features that are hard to discover (blog.ruixe.net, openchamber-dossier) [C].
- **The owner's T3-specific tools have no equivalent**: `link_pull_request`/PR watch (OpenChamber has its own PR features, which are different), T3
  linked environments (OpenChamber has Machines and SSH instead), and `t3 doctor` [I].

### Pros of staying on T3 Code (for balance; see t3code-dossier)
- Real multi-harness support, already wired into everything. The orchestrator MCP (11 tools) is usable from *any* agent. Lineage DB, typed failures, permission ceilings.
  `agy acp` is supported. Known Windows OOM fixes landed in 0.1.17, and the owner is on 0.1.14.

---

## 3. Migration, component by component

Effort = focused hours for someone who knows the repo (an agent plus the owner's review). All estimates are **[I]**.

| Component | What breaks | OpenChamber / OpenCode equivalent | Effort |
|---|---|---|---|
| **App install (Win11 + CachyOS)** | nothing | `winget install OpenChamber.OpenChamber` / AppImage or `curl … /install \| bash` (web needs Node ≥ 24.14). Desktop bundles OpenCode. | 1–2 h for both OSes |
| **OpenCode server config** | The owner already runs a shared `opencode serve --service`. The desktop app's private server would duplicate it. | Turn on "Use shared OpenCode service", or `OPENCODE_HOST`+`OPENCODE_SKIP_START`. For scripting, `openchamber startup enable --port N --api-only --ui-password` (systemd `--user` / Task Scheduler). Check the Windows two-process plugin DB issue. | 2–4 h |
| **Provider auth** | T3 instances `claudeAgent`, `claude_pro`, Codex, `agy` | `claude auth login` → `claude-agent`. ChatGPT sign-in for Codex models. OpenCode Go is native. Strata already in `~/.config/opencode/opencode.json` (add a dummy key or `{env:}` if it shows as not connected). **Antigravity: no equivalent.** **claude_pro second account: unknown.** The owner runs Claude Code with a non-default config dir (`~/.claude-max`). `claude-agent` inherits the OpenCode server's environment, and the spec clears only three variables. So `CLAUDE_CONFIG_DIR` in the server's environment, or a wrapper script set through `OPENCODE_CLAUDE_PATH`, probably selects *one* account [I]. Two accounts at once is unknown. | 2–4 h, plus 2–4 h of trial and error on the second Claude account |
| **MCP servers** (Blender, Context7, Serena, unreal) | The `t3-code` orchestrator MCP disappears | Re-add in Settings → MCP (written to OpenCode config). Serena needs its context set for OpenCode. Orchestration moves to the OpenChamber agent tool and CLI. | 1–2 h |
| **Skills** | Little | OpenCode reads `~/.claude/skills`, `~/.agents/skills` and project `.claude/skills` with SKILL.md. The owner's personal skills live in `~/.claude-max/skills` (frontend-design, impeccable, ui-ux-pro-max, synced) [V local], so add that folder to the `skills` array in `opencode.json`. Check each skill that calls T3 tools (deep-research uses `Agent`/subagents, so behaviour changes under OpenCode subagents). | 2–4 h |
| **Rules corpus** (global CLAUDE.md generated by `bin/agent-usage`, AGENTS.md, GEMINI.md, project CLAUDE.md files) | **The longest task.** Claude Agent ignores CLAUDE.md, so rules must live in AGENTS.md. The text assumes `delegate_task`, `t3_thread_*`, `orchestrator_capabilities`, `t3_mcp_server_update`, `link_pull_request`, T3 handoff (`agent-usage` ~l.389–397), Claude advisor and Workflow tools. | Move rules to `~/.config/opencode/AGENTS.md`. It exists, but it is a hand-written 15-line lean ruleset for local models, not generated by `agent-usage`, so it gives no head start [V local]. Rewrite delegation, review-routing and handoff sections around `openchamber session` / leads / workflows. Remove the provider-harness assumptions. | 1.5–3 days |
| **`bin/dispatch`** (154 lines; `t3 thread start/show` polling) | All `t3 thread` calls | `openchamber session create --directory <repo> --worktree <name> --model <p/m> --agent build --prompt "$(cat TASK.md)" --wait --json`, then read RESULT.md from the worktree. Update `tests/dispatch.py` and `tests/e2e.py`. Simpler than today: the worktree is bound natively, so no `worktreePath=null` workaround [I]. | 0.5–1 day |
| **`bin/agent-usage`** (1,689 lines; 36 T3-tool references; `providers.json` keyed on `t3.instanceId`) | ROUTES map to T3 instances. Quota readers for agy become pointless. Handoff text is T3-specific. Global-rules generator. | Re-key routes to OpenCode `provider/model` IDs. Keep family-based review exclusion. The Go-spend reader already uses `opencode.db`. Optionally consume OpenChamber's quota data. Keep `--self-test` green. | 1.5–2.5 days |
| **Stats** (`bin/agent-workflow-stats` reading `statev2.sqlite`; `tests/workflow_stats.py`) | Data source is gone | Read `~/.local/share/opencode/opencode.db` (sessions with `parentID` for lineage, `session_message` tokens/cost), or `GET /api/usage-history`. Lineage semantics need re-mapping. | 0.5–1 day |
| **`bin/loop` + `tests/workflow.py`** (in progress) | Built on T3 threads | Either port it to an OpenChamber workflow (`.openchamber/workflows/*.js`, schedule or webhook triggers) or onto the session CLI. Best to **pause it until the decision is made** to avoid building it twice. | 0.5–2 days |
| **Watchdogs / scheduled tasks** (`bin/mem-watchdog`, `t3-tmp-clean.service`, T3 scheduled tasks) | `PROTECTED` lists `t3`/`t3code`. The process classifier knows `opencode serve`/`acp` and `claude` stream-json, but not `openchamber`/node. | Add `openchamber` to `PROTECTED` and the classifier. T3 scheduled tasks become `openchamber schedule create … [--goal]`. | 2–4 h |
| **`bin/strata-panel`** (port 8099, proxies Strata `/metrics`) | nothing | No change. Optionally becomes an OpenChamber right-rail extension (SDK) later. | 0 h |
| **T3-Setup repo itself** (`install.sh` 35, `install.ps1` 21, `check.sh` 23 T3-mentioning lines; `config/t3-settings.json`, `providers.json`; SPEC and VPS guide) | The repo's purpose is "rebuild T3 Code" | Add an OpenChamber install/config path (`startup enable`, shared service, MCP into OpenCode config), update checks, tests and docs. Keep it additive per project rules. | 1–2 days |
| **Habits and validation** (live runs on both OSes, phone pairing, e2e acceptance) | — | Run real dispatch, review and loop cycles on Windows and CachyOS. Pair the phone. | 1–2 days |

### Total estimate

- **Full switch: about 8–16 focused days.** The table's hour rows sum to 12–24 h (≈ 1.5–3 days) and its day rows to 6.5–13.5 days. In wall-clock time, with the owner reviewing and other work running alongside,
  that is **3–5 weeks**. The critical path is the rules corpus → `agent-usage` → `dispatch` → e2e tests. **Irreducible losses**: Antigravity as a worker,
  Claude Code and Codex CLI harness features (advisor, hooks, auto mode), and possibly the second Claude account. No amount of effort recovers these
  inside OpenChamber.
- **Hybrid / parallel run (recommended first)**: keep T3 Code as the control plane and install OpenChamber pointed at the **same shared
  `opencode serve --service`**, so sessions, providers and Strata are shared. No T3-Setup change is needed.
  **Risk:** OpenChamber restarts the shared service when it finds a newer installed OpenCode (docs: /opencode-server/). If T3's OpenCode harness
  uses that same service (mem-watchdog sees both `opencode serve` and `opencode acp`; check which one T3 spawns), this could kill in-flight
  T3 workers. Until that is checked, run the trial on **OpenChamber's own private server**, or pin the OpenCode version.
  1. Install and attach: about 2 h.
  2. Connect `claude-agent` and ChatGPT and confirm whether two Claude logins work: about 2–4 h.
  3. Try one hand-run `openchamber session create --worktree --wait --json` dispatch, one Workflow and one Lead: about 3–4 h.
  4. Check phone pairing and the Windows stability of two clients on one server (the docs warn about plugin DB locking): about 1–2 h.

  That is **about 1–1.5 days**, fully reversible, and costs only disk space and a second background process (Node). Decide after that trial, using these
  go/no-go criteria: is the second Claude account workable, how much does losing Antigravity matter to the routing, and is Windows stable over a week of use.

---

## Inferences (not directly sourced)

- With `claude-agent`, Claude and other models share one OpenCode history, so a session can switch model mid-way. This is a real advantage over T3,
  where switching harness means a new thread with a fresh context.
- OpenChamber's usage and failover features overlap about a third of `agent-usage` (quota reading). They do not cover its route table,
  family-based review exclusion or rotation across subscriptions.
- Because every worker becomes "OpenCode + model", cross-family review still works at the *model* level (Claude vs GPT vs GLM/DeepSeek/Qwen),
  but with Antigravity gone the Gemini family is only reachable by API key, so the review rotation loses one family.
- With leads, workflows and the `parentID` session API, OpenChamber's orchestration depth is now comparable to T3's for in-app use. What it lacks is an
  MCP surface for *external* agents.

## Gaps

- Whether `claude-agent` supports two Claude logins at once (e.g. `CLAUDE_CONFIG_DIR` per provider instance). Not found.
- Whether the `openchamber session` CLI auto-discovers a desktop-managed instance, or needs `--port` plus the UI password. Not tested live.
- OpenCode v2 rules loading: does it still read `CLAUDE.md` as a fallback when there is no AGENTS.md? (V1 did.) Not verified. Irrelevant if rules move to AGENTS.md.
- The Antigravity ToS revision (2026-12-01) is reported only in a GitHub comment. Not verified at antigravity.google/terms.
- The "less usage via Agent SDK" claim is second-hand.
- Reddit coverage of OpenChamber remains thin (openchamber-dossier). I found no first-person account of a T3 → OpenChamber migration.
- The CLI's first shipped version is narrowed only to "≤ v2.8.0": absent in the v2.7.0 tag, present in v2.8.0.

## Sources

| Source | Kind | Date |
|---|---|---|
| https://github.com/openchamber/openchamber/issues/8725 (maintainer: one runtime) | primary | 2026-12-25 |
| https://github.com/openchamber/openchamber/issues/6239 (Antigravity not planned) | primary | 2026-11-27 |
| https://github.com/openchamber/openchamber/issues/2010 (ACP not planned) | primary | 2026-10-05 |
| https://github.com/openchamber/openchamber/issues/8259 , /8702 , /7835 , /9734 , /8250 , /9861 | primary | Nov–Dec 2026 |
| `packages/web/bin/lib/DOCUMENTATION.md`, `cli-control.ts`, `server/lib/openchamber-control/DOCUMENTATION.md`, `server/lib/usage-history/DOCUMENTATION.md` (openchamber repo; session CLI present in tags v2.8.0–v2.12.1) | primary (source) | main @ 2026-12-30 |
| https://openchamber.dev/changelog/ (2.7.0–2.12.1) | vendor | Nov–Dec 2026 |
| https://openchamber.dev/llms.txt , GitHub README | vendor | Dec 2026 |
| https://docs.openchamber.dev/providers/ , /integrations/ , /opencode-server/ , /agent-control-tool/ , /workflows/ , /leads/ , /mcp/ , /skills/ | vendor docs | Dec 2026 |
| https://github.com/anomalyco/opencode/pull/58782 + spec `Tarquinen/opencode@claude-agent-provider:specs/v2/claude-agent-provider.md` | primary | 2026-10-30 |
| https://opencode.ai/docs/server/ , https://opencode.ai/docs/skills/ | vendor docs (OpenCode) | Dec 2026 |
| https://automater.ai/news/opencode-2-2-3-claude-agent-provider-claude-code-login/ , https://cellcog.ai/blog/opencode-claude-subscription/ | secondary news | Oct–Nov 2026 |
| https://blog.devgenius.io/jump-ship-in-minutes-codex-oauth-now-works-in-opencode-d2708c32f571 , https://numman-ali.github.io/opencode-openai-codex-auth/ | community | 2026 |
| https://github.com/openchamber/opencode-cursor , https://www.morphllm.com/comparisons/opencode-vs-cursor | primary / comparison | Dec 2026 |
| https://paseo.sh/alternatives/openchamber | competitor (biased) | undated |
| GitHub API (stars 14,166; 775 open; Dec opened 939 / closed 834; contributors) | primary | 2026-12-30 |
| Local repo: `bin/dispatch`, `bin/agent-usage`, `bin/agent-workflow-stats`, `bin/mem-watchdog`, `bin/strata-panel`, `install.*`, `check.sh`; `~/.config/opencode/` listing | local | 2026-12-30 |
