# OpenChamber round 3: can the workflow run on OpenChamber alone? (Claude, 2026-12-30)

Scope: whether OpenChamber can fully replace T3 Code, with no T3. This note builds on
`openchamber-round2-claude.md`, `openchamber-round2-codex.md`, `t3setup-dependency-audit.md` and
`reports/OpenChamber versus T3 Code.md`, and does not repeat them.

Versions:
- OpenChamber v2.12.1, tagged 2026-12-26. Its bundled OpenCode is 2.6.7.
- **The local OpenCode is 2.5.1**, both the `opencode --version` output and the shared service's state file.
- OpenChamber is **not installed** on this machine today: not on PATH, no `%LOCALAPPDATA%\Programs\@openchamberelectron`.
  So every OpenChamber claim in this round is **[V-src]**, and the live OpenChamber CLI checks are round 2's, not mine.

Labels:
- **[live]**: I ran it on the owner's Windows 11 machine on 2026-12-30.
- **[V-src]**: read in tagged source (`openchamber@v2.12.1`, `opencode@v2.6.7` unless stated).
- **[V-doc]**: first-party docs, accessed 2026-12-30.
- **[C]**: community or third-party claim.
- **[I]**: my inference.

---

## Direct answer

**The work you dispatch today can be matched on OpenChamber, and in places beaten. Interactive work cannot.**
`bin/dispatch` already moved thread lineage into files on disk. So the T3 MCP server is not load-bearing for the
dispatch → loop → stats pipeline. Any shell can drive the OpenChamber session CLI or the plain OpenCode v2 HTTP API, and
neither needs the desktop app. What OpenChamber-only loses is the *harness* for interactive and main-thread work. There is
one escape hatch the earlier rounds missed: dispatch can call `claude -p`, `codex exec` and `agy -p` **directly**. That keeps
every harness feature for dispatched work, with no control plane at all, at the cost of GUI visibility.

### Verdict per loss

| Loss | Dispatch-style work (fire and forget, TASK.md → RESULT.md) | Interactive and main-thread work | Notes |
|---|---|---|---|
| **T3 orchestration MCP** (`delegate_task`, `t3_thread_*`) | **Same or better.** Session CLI or OpenCode HTTP API, idempotent IDs, `parentID` wake, HTTP model switch | **Worse.** No MCP surface for agents outside OpenChamber; they shell out to the CLI. Inside OpenChamber, the Agent Control Tool and Leads cover it | §1 |
| **Mid-thread model switch** (`t3_thread_configure`, MCP only in T3) | **Better.** `POST /api/session/{id}/model` is plain HTTP, present since OpenCode 2.2.3, scriptable from the watchdog | **Better**, with a semantic caveat: history is kept, whereas T3's handoff uses `freshContext` | §2.4, untested live |
| **Antigravity worker** | **Same** if dispatch runs `agy -p` directly. **Slightly worse** via an OpenCode subagent plugin | **Worse.** No top-level Antigravity session in the GUI. It becomes a tool another model calls | §2.1. The current ToS text permits both routes |
| **Codex CLI harness** | **Same** for models (ChatGPT sign-in) or via `codex exec` direct. The loss is the `agent-usage --hook codex` HANDOFF warning, `codex-defaults.toml` and native resume, none of which matter for one-shot work | **Worse.** No native Codex resume, approvals or App Server events | §2.2 |
| **Claude Code harness** | **Same** if dispatch runs `claude -p` with `CLAUDE_CONFIG_DIR`. **Worse** via `claude-agent`: no hooks, no CLAUDE.md, no advisor, TeamClaude bypassed | **Worse.** Advisor Opus, hooks, plugins (ponytail, unreal skills), the Explore override and the 35 KB global CLAUDE.md are all gone | §2.3. **TeamClaude bypass is a new blocker** |
| **bin/loop** | **Same, near-zero port.** Loop is T3-free and talks only to dispatch's stdout | n/a | Do **not** rebuild it as a Workflow (§1.3) |

**Bottom line.** OpenChamber-only is feasible if the owner accepts that **main-thread and interactive sessions run
OpenCode's harness**: no Claude advisor, no Claude Code hooks, no native Codex or Antigravity sessions. The automation side
(dispatch, loop, stats, watchdog model switch) is equal or better, at about **7–14 focused days**, down from the report's 8–16.
The best plan is still a **permanent hybrid**, about **2–3 days**. T3 keeps the Claude Code, Codex and Antigravity main
threads; dispatch gains an OpenCode backend; OpenChamber is the cockpit for OpenCode, Strata and Go work.

---

## Findings (cited)

### 1. Orchestration without the T3 MCP server

#### 1.1 The OpenChamber session CLI: exact surface [V-src]

From the help text in `packages/web/bin/lib/commands-session.ts` (v2.12.1, around line 219):

```
openchamber session list   [--dir <path>] [--limit N] [--all] [--with-status]
openchamber session create --dir <path> | --project <id>  [--title T] [--prompt P] [--wait] [--last-assistant]
                           [--worktree <name> --branch <b> --start-ref|--base <ref> --upstream|--no-upstream]
                           [--model <provider/model>] [--agent <id>] [--variant <id>] [--goal [--goal-token-budget N]]
openchamber session send     --session <id> --dir <path> --prompt <text> [--wait] [--model ...] [--agent ...]
openchamber session fork     --session <id> --dir <path> --prompt <text> [--message <id>] [--wait]
openchamber session status   --session <id> --dir <path>
openchamber session messages --session <id> --dir <path> [--last | --last-assistant | --limit N | --all] [--role ...] [--wait]
output:  -p/--port <port>  --json  -q/--quiet        wait: --timeout <s> (default 600, max 86400; requires --wait)
```

- `--model` must be `provider/model` (validated at line 66). Example: `claude-agent/sonnet-pro`, `strata/qwen4-35b-...`.
- A `--wait` that ends because the session waits on the user **exits non-zero**, in `--json` mode too
  (`DOCUMENTATION.md` line 62).
- `messages` returns **text parts only**: tool, reasoning and file parts are dropped (line 63). That is harmless for
  dispatch, because RESULT.md is a file.
- Every `create` reserves a **6-minute provisioning window** for worktree and setup commands. With `--wait`, the wait
  timeout is added on top (line 182).
- **There is no `abort` or `interrupt` subcommand** and no `--parent`. To cancel, use OpenCode's
  `POST /api/session/{id}/interrupt` (§1.2).

**Authentication from a headless agent shell** [V-src: `cli-api-target.ts`, `cli-http.ts`, `cli-args.ts`]:

- **Target resolution.** `resolveTargetPort()` uses `--port` only when given explicitly. Otherwise it **prefers the
  desktop instance** if one runs. Failing that, it uses the single discovered CLI or lifecycle instance. With several
  instances it uses the default port if healthy, else errors.
  → **Scripts must always pass `--port`**, or they will silently target the desktop app when it is open.
- **Desktop instance.** The CLI reads the desktop's local port and bearer token from its settings file
  (`readDesktopLocalClientTokenFromSettings`). Same user and same machine is enough: the desktop's changing port and
  password **do not** break the CLI.
  - This answers the report's open gap #2: yes, it auto-discovers.
- **CLI-launched instance.** The UI password is resolved in this order: explicit `--ui-password`, then the instance
  file (where a *generated* password is stored), then `OPENCHAMBER_UI_PASSWORD`.
  - A password supplied through `OPENCHAMBER_UI_PASSWORD_FILE` is **not** stored in the instance state, so pass it
    to the CLI explicitly.
  - `--ui-password` is a global flag: "Authenticate to a password-protected runtime" (`cli-args.ts` around line 805).
- **Login rate limit.** Each CLI call exchanges the password for a cookie through the UI login route
  (`ui-auth/login-rate-limit.ts`).
  - The limit is 10 failed attempts per 5 minutes per IP (3 with no IP), then a **15-minute lockout**.
  - `clearRateLimit` runs on success, so correct polling is fine. **A poll loop with a wrong or rotated password locks
    itself out for 15 minutes.** [V-src; that success clears the count is I]

#### 1.2 Driving the OpenCode v2 HTTP API with no OpenChamber at all [V-src + live]

The OpenAPI schema in 2.6.7 (`packages/protocol/openapi.json`) has 174 paths, 48 of them for sessions. The ones that matter:

| Need | Route | Behaviour (schema description) |
|---|---|---|
| spawn | `POST /api/session` `{id?, parentID?, title, agent?, model?, location:{directory}}` | "If a session with this ID already exists, it is returned unchanged, so retries are safe." With `parentID`, the child "sends its last reply to the parent as a `<background-result kind="subagent">` message and wakes the parent." |
| prompt | `POST /api/session/{id}/prompt` `{id?, text, files, agents, skills, metadata, delivery, resume}` | Returns after the prompt is queued |
| poll | `GET /api/session/active`, `GET /api/session/{id}`, `GET /api/session/{id}/message` | — |
| block | `POST /api/experimental/session/{id}/wait` | "Returns at once when idle. Experimental: may change." |
| stream | `GET /api/event` (SSE) | — |
| cancel | `POST /api/session/{id}/interrupt` | Stops the agent "if it is running in this server process" |
| **switch model** | `POST /api/session/{id}/model` `{model:{providerID,id,variant?}}` | "Change the model the session uses from its next model call on." |
| switch agent, move | `POST /api/session/{id}/agent`, `POST /api/session/{id}/move {directory}` | — |

- **Version check.** `model`, `interrupt` and `wait` are all present in the OpenCode tags v2.2.3, v2.4.0, v2.5.1 (the
  owner's version) and v2.6.7 [V-src].
- **Auth.** HTTP Basic, user `opencode`, with the server password. The schema declares no `securitySchemes`.
- **Rate limiting.** None found in a code search of `anomalyco/opencode` for "rate limit" under `packages/server`. It
  is a loopback server, so this is "not found", not "none".

**Live probe on the shared service [live, 2026-12-30]:**
- The shared service writes its address and password to **`~/.local/state/opencode/service.json`**:
  `{id, version:"2.5.1", url:"http://127.0.0.1:28894", pid, password}`.
- `~/.config/opencode/service.json` holds only `password`.
- So a headless script discovers the port and password from the state file, and port drift doesn't matter.
- Results:
  - `GET /api/session/active` with Basic auth → **200** `{"data":{}}`
  - `GET /api/session?limit=3` → **200**, with sessions listing `location.directory` and `model`
  - No auth → **401**.

Conclusion: an agent with no OpenChamber can spawn a worker in a worktree, prompt it, wait, read the reply and cancel
it, all over loopback HTTP. RESULT.md stays the source of truth. OpenChamber adds the GUI view of those sessions,
because both front ends read the same OpenCode DB.

#### 1.3 Leads and Workflows versus `bin/loop`

The workflow API, from `server/lib/agent-tool/workflow-guide.ts` [V-src] and docs.openchamber.dev/workflows [V-doc]:

- `agent(prompt, { id, forkFrom, label, phase, agent, model, schema, target })` resolves to text, to the JSON matching
  `schema`, or **`null` when the agent failed**. `model` is `provider/model#variant`.
- Limits: 8 concurrent, 200 per run. `step()` stores non-deterministic values so a resume replays them.
- Triggers: cron, PR or webhook. At most 10 per workflow; concurrency up to 10; 5 queued events.
- **"No imports, files, network or timers: agents read and write files and run commands, the script only coordinates them."**
- `agent()` has **no worktree or directory option**. Triggered runs start "as new sessions in the workflow's folder."
- **Approval.** "No run starts for the first time without the user's approval": a click, the trigger switch, or the
  `agentWorkflowAutoApprove` setting (`workflows/DOCUMENTATION.md` §Invariants).
  - Any edit to the file switches its triggers off again.
  - Workflow agents cannot start workflows.
  - No CLI is documented for workflows. The HTTP routes `POST /api/openchamber/workflows/start` and
    `/:runId/{resume,stop}` exist, but as UI routes.

Mapping the owner's loop semantics:

| bin/loop feature | Can a Workflow express it? |
|---|---|
| Queue in `.dispatch/queue/*.json` | **No.** The script has no file access. Only `meta.args` or a trigger can feed it |
| Route through `agent-usage --route` (quota-aware) | **No.** The script cannot run commands. The model list would be static, or an agent must run `agent-usage` and hand the pick back through a `schema` |
| Retry with `--not <family>` exclusion | **Partly.** A JS loop over a static family → model map with a `null` check works, but quota awareness is lost |
| Classify strictly from git and file artifacts (`classify_attempt`) | **No, not deterministically.** It becomes an LLM judgment through a schema agent, which is the thing loop exists to avoid |
| Park after N attempts, `runs.jsonl` | Only in run results, which the Workflows panel keeps. There is no file append |
| Per-task worktree | **No.** There is no worktree option on `agent()` |
| Unattended start | Only with the auto-approve setting or a trigger, and triggers turn off on every edit |

**Recommendation [I]: keep `bin/loop` exactly as it is, driving `bin/dispatch`.**
- `bin/loop` (881 lines) has **zero T3 calls**. Its only T3 trace is a fake `t3` shim in its self-test (`bin/loop:721-752`).
- It parses dispatch's stdout with regexes (`bin/loop:56,60,167,169`). So if dispatch's output lines stay a frozen
  contract, loop needs only new provider and model keys in `model_family()` (`bin/loop:129`) and a new self-test shim.
- Leads and Workflows are worth using for *interactive* fan-out from inside OpenChamber, not as the loop engine.

#### 1.4 Does any of this need the desktop app? [V-doc + V-src]

**No.** Three headless options work on Windows and Linux:

- **`opencode serve --service` alone.**
  - Already running on this machine [live].
  - Enough for the HTTP-API dispatch backend.
  - No OpenChamber involved, but also no Workflows, Leads or OpenChamber session CLI.
- **The OpenChamber CLI server.**
  - `openchamber` starts a background server; `--foreground` keeps it attached.
  - `openchamber startup enable --port N --api-only --ui-password ...` installs **systemd `--user`** on Linux (with
    `OOMPolicy=continue`, and a linger warning) and **Task Scheduler** on Windows.
  - It snapshots the environment (minus `PATH` and injected variables), which matters for `ANTHROPIC_BASE_URL` (§2.3).
- **Workflows, Leads and the Agent Control Tool** run on the OpenChamber server, not the desktop app.
  - With an *external* OpenCode server they need the OpenChamber plugin registered in OpenCode's config.
  - They are unavailable on remote OpenCode servers.

Caveats:
- **Windows.** The standalone CLI runs on Bun while the bundled OpenCode runs on Node, so plugins that launch `.cmd`
  or `.bat` files may fail. Some plugins can't share a DB across two processes [V-doc].
- **Linux AppImage** and other non-deb/rpm installs: triggers fire only while the server runs, which a startup service covers.

**Restart hazard, re-checked [live].** OpenChamber "restarts the shared service when it finds a newer OpenCode."
- T3's OpenCode harness **does** use the shared service. The parent T3 thread that launched this task, Strata through
  the OpenCode harness, lives on the shared service: session `ses_d37fa4…` has its directory in this worktree, and its
  injected instruction entry key is `t3-code`.
- T3 *also* runs a private `opencode serve --port=51392` as a child of `T3 Code (Beta).exe`.
- So the report's hazard stands for the hybrid setup.
- Mitigation [V-doc]: connect OpenChamber through `OPENCODE_HOST` + `OPENCODE_PASSWORD` + `OPENCODE_SKIP_START=true`.
  "OpenChamber never starts or restarts a server it connects to that way."
  - Trade-off: the service's port changes when the service restarts, so a wrapper must read it from the state file
    first [I].

### 2. The harness losses, one by one

#### 2.1 Antigravity

**Terms of service [V-doc, antigravity.google/terms, read 2026-12-30].** The current §6 text:

- **Prohibits:**
  - using Antigravity credentials or OAuth tokens "directly within third-party software"
  - altering or circumventing the runtime
  - "repurposing the Antigravity harness to act as a raw model proxy for an external agent loop or inference backend"
  - pooling or reselling entitlements
- **Permits** running the *unmodified* harness through supported interfaces, including:
  - "wrapping it with a third-party user interface (e.g., via agent client protocol)"
  - "calling it as a tool or subagent from another harness"
  - "using the Antigravity CLI in headless mode"
- Penalty: suspension of Antigravity access "with an appeal path", with "no impact on your broader Google account".
- **The 2026-12-01 revision date is not verified.** The page shows no date, and the Wayback CDX query returned 429. The
  date comes only from lucaspeyrin's comment on #6239 (2026-12-01) [C].
- The maintainer's refusal on 2026-11-27 predates that comment. Since then, mattv8 reported being "banned again" for
  using the subscription with OpenChamber (Dec 1) [C].

**What the text implies for each type of plugin [I, from the §6 wording]:**

| Plugin type | Examples | ToS reading |
|---|---|---|
| Tool or subagent: spawns unmodified `agy -p` | **chigarow/antigravity-for-opencode** (`opencode-agy`), carson2222/opencode-antigravity, BrainerVirus/opencode-gemini-agent | **Permitted** ("tool or subagent", "headless mode") |
| ACP whole-turn, where agy runs its own tools | anomalyco/opencode PR #68406 | Permitted ("third-party UI via ACP") |
| ACP where OpenCode executes agy's tools | NeuralNomadsAI/opencode-agy-agent, Zozi96/opencode-plugin-antigravity-acp | **Gray.** Closer to "model proxy for an external agent loop" |
| Provider: agy as a model inside OpenCode's loop | furkanyolal/antigravity-provider-for-opencode, raultov/opencode-agy-bridge | **Likely prohibited** ("raw model proxy") |

**Maintenance and quality** (GitHub API, 2026-12-30):

- **chigarow/antigravity-for-opencode** is the only mature option.
  - Stats: 45★, created 2026-06-22, pushed 2026-12-21, MIT, 59 commits, a single author, **no releases**.
  - Supports OpenCode 1.x and 2.x; on 2.x it cancels the subprocess on abort.
  - Tool `agy` with arguments: `prompt`, `tier`, `dir`, `timeout` (default 15 minutes, max 4 hours), `yolo`,
    `sandbox`, `continue`/`conversation`, `model`.
  - Safety: allowlisted environment, secret scrubbing, output caps, a double timeout. yolo needs `sandbox:true` and
    `AGY_ALLOW_YOLO=1`.
  - It reuses agy's own login and claims "zero additional calls".
  - **There is no worktree support**: `dir` must sit inside `AGY_WORKSPACE_ROOT`.
  - It covers the `antigravity-claude` pool through its Claude Sonnet and Opus 5.5 tiers.
- **Every other plugin** has 0–2★ and is days or weeks old: carson2222 (Dec 2), BrainerVirus (Dec 26), NeuralNomadsAI
  (Nov 23).
- **PR #68406** (ACP at the OpenCode layer, flag `antigravity`) is **open and unreviewed**. A maintainer declined a
  dedicated built-in Antigravity provider (#65419, per the PR's comment of Dec 24), and generic ACP client support is
  tracked in #66354.
  → Native support is not coming soon.

**Does T3's Antigravity use survive if T3 stays? [I]** Yes. T3 runs `agy acp`, the unmodified harness wrapped by a
third-party UI over ACP, which is the explicitly permitted case.

**OpenChamber-only workaround, ranked:**
1. dispatch calls `agy -p --output-format json --model ... --add-dir <wt> [--sandbox]` directly. The flags were
   confirmed with `agy --help` [live]. The quota reader in `agent-usage` keeps working.
2. Main-thread models call `opencode-agy` as a subagent tool.

Risk: medium. A single-maintainer plugin, Google ToS that changes often, and a reported recent ban on a different
(direct) usage pattern.

#### 2.2 Codex CLI as a harness

- OpenCode's `openai` integration offers "Sign in with ChatGPT" (the API transport) and legacy Codex login (the Codex
  backend). Both are model transports with no Codex harness [V-src, round-2 Codex].
- **What is lost:**
  - native Codex resume and thread operations
  - Codex sandbox and approval modes (replaced by OpenCode allow/ask/deny and OpenChamber's Ask, Safety net or Accept)
  - App Server events
  - `codex-defaults.toml` (`gpt-5.6-luna`, low effort)
  - **`codex-hooks.json` → `agent-usage --hook codex`**, the PostToolUse HANDOFF warning (`config/codex-hooks.json`)
  - `~/.codex/AGENTS.md` rules (`providers.json` `rules`)
- **For dispatch, does it matter? [I]** Barely.
  - Dispatch workers never resume: one thread per task, settle, read RESULT.md.
  - Approvals are auto in dispatch anyway.
  - Effort and model travel as `--model provider/model --variant`.
  - The HANDOFF hook warns about the *main* thread's limits, which a dispatched worker doesn't own.
- **If native behaviour is wanted:** `codex exec -C <wt> -m <model> -s workspace-write` (flags confirmed with
  `codex exec --help` [live]; it also has `--worktree` and `--ephemeral`) keeps Codex's harness, hooks and
  `AGENTS.md`, with no control plane.
- Usage reading through `codex-log` keeps working either way.
- Note: OpenChamber's Codex quota display reads `$CODEX_HOME/auth.json` (#8702).

#### 2.3 Claude Code as a harness: what the owner actually relies on today [live, local files]

`~/.claude-max/settings.json` keys: `env`, `hooks`, `enabledPlugins`, `extraKnownMarketplaces`, `advisorModel`,
`theme`, `switchModelsOnFlag`.

| Feature in use | Evidence | Under `claude-agent` (spec: "Not used: Settings files in `~/.claude`…, CLAUDE.md files, hooks, MCP servers and skills", auto mode, ultracode, agent teams) |
|---|---|---|
| **TeamClaude account pool**: `env.ANTHROPIC_BASE_URL = localhost:3456` | settings.json `env`; README "One pool of Claude accounts … moves on at 98 %"; `agent-usage` `usage.type: teamclaude` reads `localhost:3456/teamclaude/status` | **Bypassed.** The settings file is ignored, so Claude calls go straight to Anthropic on whichever login `configDir` points at. Pooling, the 98 % auto-move and the API-credit last resort all stop. The `agent-usage` Claude reader sees no traffic. **Fix [I]:** set `ANTHROPIC_BASE_URL` in the OpenCode server's own environment (`opencode service set env`, or before `startup enable`, whose snapshot keeps user exports). Round 2 found the spec clears only `CLAUDE_CODE_EFFORT_LEVEL` and `MCP_TOOL_TIMEOUT`, so it probably passes through, but this is **untested**. It also **conflicts with the report's configDir-alias story**: with TeamClaude in front, the per-account aliases are moot or harmful, so pick one |
| **`advisorModel: "opus"`** | settings.json; the global rules lean on it ("Sonnet consults Opus before…") | **Lost.** No equivalent. The nearest are an explicit second agent or OpenChamber Session Goals' auditor |
| **PostToolUse hook `agent-usage --hook claude`** (HANDOFF warnings) | settings.json, **registered 5 identical times**, an incidental idempotence bug in `agent-usage --install` | **Lost.** A substitute is an OpenCode plugin hook, or relying on OpenChamber's quota failover |
| **Plugins**: `ponytail@ponytail` (SessionStart mode hook and skills), `unreal-engine-skills-for-claude-code` | `enabledPlugins` | Hooks are **lost**. The ponytail *OpenCode* plugin already exists (`~/.config/opencode/opencode.jsonc` → `@dietrichgebert/ponytail`). The skills need their folders added to `skills` paths |
| **Explore agent override** (`model: haiku`, `omitClaudeMd`, disallowed tools) | `~/.claude-max/agents/Explore.md`, `config/claude-explore.md` | Lost. Recreate it as an OpenCode agent |
| **Global rules**: `~/.claude-max/CLAUDE.md`, 35 KB, 12 T3-tool references | file | Not read. OpenCode reads `~/.config/opencode/AGENTS.md` (today a 1.7 KB lean local-model ruleset) and falls back only to `~/.claude/CLAUDE.md`, never `~/.claude-max` [V-doc opencode.ai/docs/rules] |
| **Personal skills** (`frontend-design`, `impeccable`, `ui-ux-pro-max`, synced) | `~/.claude-max/skills` | Reachable after adding the path to OpenCode `skills` |
| Statusline, `switchModelsOnFlag` | settings.json | Cosmetic, lost |

**Rules-loading trap for project files [V-doc + I].**
- OpenCode: "A directory's `AGENTS.md` always wins over its `CLAUDE.md`." This repo's `AGENTS.md` is a single line,
  "[CLAUDE.md](CLAUDE.md) applies word for word to every agent", and OpenCode does not follow markdown links. So an
  OpenCode worker probably gets *only that line*, not the project rules.
- Fix: add `"instructions": ["CLAUDE.md"]` to the OpenCode config. Relative entries are searched from the workspace up to
  the project root [V-doc].
- This probably affects T3's OpenCode workers **today** too [I].
- Probe [live]: `GET /api/experimental/session/{id}/instructions/entries` on the T3 session in this worktree returned only
  T3's injected `t3-code` entry. File-based `AGENTS.md` content isn't exposed by that route, so the probe was inconclusive.

**For dispatch [I]:** `claude -p` with `CLAUDE_CONFIG_DIR=~/.claude-max` (or `-pro`) keeps everything above: hooks,
CLAUDE.md, advisor, plugins and TeamClaude. It needs no T3 and no OpenChamber.

#### 2.4 Mid-thread model switch

- **OpenCode:** `POST /api/session/{id}/model` takes effect "from its next model call on" [V-src, tags 2.2.3–2.6.7]. A
  per-prompt override exists too: `session send --model` in the OpenChamber CLI, and `model` on session create.
- **Compared with T3:** in T3 it is only the `t3_thread_configure` MCP tool, with no CLI (audit §2.3).
- **So the `agent-usage --watchdog` and handoff flow can be plain HTTP:** `interrupt`, then `model`, then `prompt`.
- **Semantic difference:** the history stays in one OpenCode session, while T3's handoff deliberately uses
  `freshContext: true`. A fresh-context handoff in OpenCode is a new session, optionally a child via `parentID`.
- **Unverified:** switching *away from* and *back to* `claude-agent` mid-session (that provider keeps one long-lived
  `claude` process per session); quality after a cross-provider switch; and whether `model` applies mid-run or only after
  the current turn.

---

## Target architecture sketch

### A. OpenChamber only (T3 removed)

**Runs headless (both OSes):**
- `opencode serve --service`, already running.
- OpenChamber `startup enable --api-only --port 3000 --ui-password-file …`, for the GUI, phone, Workflows and Leads.
- TeamClaude.
- strata-panel.
- Watchdogs.
- The desktop app is optional, a viewer only.

| Component | Change | Effort [I] |
|---|---|---|
| `bin/dispatch` | Swap ~25 lines of spawn/poll (`bin/dispatch:76-111`) for a **backend switch**. **Keep the stdout lines byte-identical**, because they are loop's contract. Worktree creation stays as it is (`git worktree add`); pass `--dir <wt>`, **not** `--worktree`, so `.dispatch/` keeps its layout. See the sketch below | 0.5–1 d |
| `bin/loop` | No logic change. Extend `model_family()` with OpenCode `provider/model` IDs and swap the fake-`t3` self-test shim | 1–2 h (report: 0.5–2 d) |
| `bin/agent-usage` | Re-key `providers.json` `t3:{instanceId,…}` to `{backend: opencode\|claude-cli\|codex-cli\|agy-cli, model}`. Keep `--skip/--not` families. Watchdog: `t3 list/show` → `GET /api/session/active` plus a status read; model switch → `POST /model`. Handoff text: replace `delegate_task`/`t3_thread_*` with CLI or HTTP steps. Pi cache reader → drop or re-point | 1.5–2.5 d |
| Rules corpus (the generator inside `agent-usage`) | Emit `~/.config/opencode/AGENTS.md` (global) and add `"instructions": ["CLAUDE.md"]`. Rewrite the delegation, handoff and review sections. Drop the advisor and Workflow-tool assumptions | 1.5–3 d |
| TeamClaude passthrough | `ANTHROPIC_BASE_URL` in the OpenCode service environment; decide pool versus configDir aliases; verify which account served a turn | 2–4 h |
| Antigravity | Install `opencode-agy` and set `AGY_WORKSPACE_ROOT` for main threads; add the `agy-cli` dispatch backend | 2–4 h |
| `agent-workflow-stats` | `statev2.sqlite` → `opencode.db` (sessions with `parentID`) plus `runs.jsonl` (loop already writes it) plus `GET /api/usage-history` | 0.5–1 d |
| `strata-panel` | None. Optionally an OpenChamber right-rail extension later | 0 |
| Watchdogs | `t3_running()` → check for `opencode serve`/openchamber; the Windows `--if-t3-running` gates; T3 scheduled tasks → `openchamber schedule` | 2–4 h |
| MCP and skills | Re-declare serena, context7, grep, blender and unreal in the OpenCode config; add skill paths; recreate the Explore agent | 2–4 h |
| T3-Setup installers, checks, SPEC, tests (`tests/dispatch.py`, `tests/e2e.py`) | Additive OpenChamber/OpenCode path | 1–2 d |
| Validation on both OSes | — | 1–2 d |

**Total about 7–14 focused days.**
- Savings against the report: loop shrinks to almost nothing, and the watchdog's model switch becomes HTTP.
- Additions: the TeamClaude passthrough, Antigravity wiring and the instructions fix.
- The critical path is unchanged: rules → `agent-usage` → dispatch → e2e.

**Dispatch backend sketch [I]**, keeping dispatch's stdlib-Python style:

```python
# pick = agent-usage --route output, re-keyed to {"backend": ..., "model": "provider/model"}
if pick["backend"] == "opencode":            # no OpenChamber needed
    svc = json.load(open(os.path.expanduser("~/.local/state/opencode/service.json")))
    auth = {"Authorization": "Basic " + b64(f"opencode:{svc['password']}")}
    sid = post(svc["url"] + "/api/session", {"id": stable_id, "title": title,
               "location": {"directory": wt}, "model": split(pick["model"])}, auth)["data"]["id"]
    post(f"{svc['url']}/api/session/{sid}/prompt", {"id": stable_msg_id, "text": contract(task_md)}, auth)
    # poll GET /api/session/active until sid absent (or POST /api/experimental/session/{sid}/wait), honor timeout,
    # on timeout POST /api/session/{sid}/interrupt
elif pick["backend"] == "claude-cli":        # keeps hooks, CLAUDE.md, advisor, TeamClaude
    run(["claude", "-p", contract(task_md), "--model", m, "--permission-mode", "acceptEdits"],
        cwd=wt, env={**os.environ, "CLAUDE_CONFIG_DIR": cfgdir}, timeout=T)
elif pick["backend"] == "codex-cli":
    run(["codex", "exec", "-C", wt, "-m", m, "-s", "workspace-write", contract(task_md)], timeout=T)
elif pick["backend"] == "agy-cli":
    run(["agy", "-p", contract(task_md), "--model", m, "--add-dir", wt, "--output-format", "json"], cwd=wt, timeout=T)
# unchanged: print the same "dispatch: ..." lines, then RESULT.md
```

- Using the OpenChamber CLI instead of raw HTTP is equivalent:
  `openchamber session create --port 3000 --dir <wt> --model p/m --prompt "$(contract)" --wait --timeout S --json`.
  It costs a Node dependency and adds the login limiter; the benefit is that it handles auth and errors for you.
- Prefer raw HTTP for dispatch and leave the CLI to humans.
- The `claude --permission-mode` value and the exact `agy`/`codex` sandbox choices need confirming per CLI during
  implementation. The flags were present in `--help`, but no end-to-end run was made.

### B. Permanent hybrid (recommended)

| Role | Owner |
|---|---|
| Main threads on Claude Code (advisor, hooks, TeamClaude), Codex CLI, Antigravity ACP | **T3** |
| `delegate_task` for interactive fan-out by a main thread | **T3** |
| OpenCode, Strata and Go sessions, phone access, quota and usage view, Multi-run/Fusion, Workflows/Leads for in-app fan-out | **OpenChamber** (connected through `OPENCODE_HOST`, so it never restarts the shared service T3 uses) |
| Dispatch and loop | **Neither.** dispatch gets the backend switch above. `t3` stays a backend; `opencode` HTTP is added (and is visible in both GUIs) |
| Stats | `agent-workflow-stats` reads both `statev2.sqlite` and `opencode.db` |

Effort [I], against the report's trial of 1–1.5 days:
- Trial: 1–1.5 d.
- dispatch `opencode` backend plus tests: 0.5 d.
- `agent-usage` gets a `backend` key next to `t3`, additive: 0.5 d.
- Instructions fix plus TeamClaude check: 2–3 h.
- **Total about 2–3 days.** No rules-corpus rewrite, no installer rework, no harness loss.

### Trial gate checklist

The report's six items:

1. **Two Claude accounts.** Still open. It is now also a design choice: TeamClaude pool versus configDir aliases.
2. **CLI discovery of a desktop-managed instance.** **Resolved [V-src].** The CLI reads the desktop token and port from
   settings and prefers desktop unless `--port` is given. Remaining: always pass `--port`, and verify the stored-password
   path once live.
3. **CLAUDE.md fallback in OpenCode v2.** **Resolved [V-doc]**, but with the pointer trap: `AGENTS.md` wins over
   `CLAUDE.md`, so the one-line pointer hides the project rules. Fix with `instructions`.
4. **Antigravity ToS revision and "less usage via the Agent SDK".** The ToS text is **verified as it reads today**; the
   revision date is **unverified**. The SDK-usage report is still second-hand.
5. **Two separate server pairs.** Moot if one service with `OPENCODE_HOST` is used.
6. **CachyOS.** Still open: every probe so far ran on Windows.

New items:

7. **TeamClaude passthrough.** With `ANTHROPIC_BASE_URL` set in the OpenCode service environment, does a
   `claude-agent` turn show up in `teamclaude status` and in `agent-usage`?
8. **Live model switch.** `POST /api/session/{id}/model` on an idle session and on a running one, Strata → Go →
   `claude-agent` and back. Check that it continues correctly.
9. **Instructions loading.** After adding `"instructions": ["CLAUDE.md"]`, ask a worker in this repo to quote the "Before
   work" line of the project `CLAUDE.md`.
10. **Antigravity.** Smoke-test the `opencode-agy` tool: one Hydrogen-tier read-only task in a scratch directory. Separately,
    `agy -p --output-format json` from a dispatch prototype.
11. **Headless auth.** Run `openchamber startup enable --api-only --port 3000` with a password file, then use
    `session create --port 3000 --ui-password …` from a non-TTY agent shell. Confirm the 15-minute lockout isn't hit by
    the polling cadence.
12. **Shared-service safety.** With OpenChamber on `OPENCODE_HOST`, run `opencode upgrade` and confirm that T3's sessions on
    the shared service survive (OpenChamber must not restart it).
13. **Direct-CLI dispatch.** One run each of `claude -p` (with TeamClaude), `codex exec` and `agy -p` writes RESULT.md in a
    `.dispatch/` worktree, with loop classifying from artifacts unchanged.

---

## Inferences (not directly sourced)

- The T3 MCP server's real value is *interactive* steering by agents running inside T3. For file-contract automation it is
  already redundant. That is why dispatch, loop and stats port cheaply while the rules corpus does not.
- Direct-CLI dispatch backends make the harness question **disappear for dispatched work** under *either* control plane.
  They are worth adding even if T3 stays: they remove the `worktreePath=null` cd-pin and the T3 version coupling.
- Rebuilding loop as a Workflow would swap deterministic artifact classification for LLM judgment, and quota-aware routing
  for static lists. That is a downgrade.
- An OpenCode session can't change directory except by `move`, so a worktree-per-task flow should keep dispatch's own
  `git worktree add`.
- OpenChamber's quota failover overlaps TeamClaude's job. Running both could fight: OpenChamber may switch the alias while
  TeamClaude switches the account. Choose one.

## Gaps

- No OpenChamber live probe this round, because it is not installed. The CLI auth path is from source only.
- The `/model` switch, `interrupt` and `wait` were not exercised live. No subscription inference was spent this round.
- Whether `ANTHROPIC_BASE_URL` survives into the `claude-agent` subprocess (spec says only some variables are cleared;
  untested).
- The ToS revision date. A follow-up should snapshot `antigravity.google/terms` with a date for the record.
- Whether successful UI logins reset the limiter counter (`clearRateLimit` exists; its call site was not read).
- Whether OpenCode loads `AGENTS.md`/`CLAUDE.md` for sessions created over HTTP with `location.directory` in a
  `.dispatch/` worktree, which sits inside the repo, so it should [I].
- CachyOS and the systemd `startup enable` path were not tested.
- Incidental: `~/.claude-max/settings.json` has the `agent-usage --hook claude` PostToolUse hook **5 times**. That looks like
  a non-idempotent `--install`. Not in scope; flag it for a backlog item.

## Commands run (all read-only, 2026-12-30, Windows 11)

- `opencode --version` → `v2.5.1`. `which openchamber` → not found.
- `ls ~/.config/opencode`. Read the key lists of `opencode.json` and `opencode.jsonc` (ponytail plugin, blender MCP disabled).
- Process list: `opencode serve --service` (pid 23464, no parent), `opencode serve --hostname=127.0.0.1 --port=51392`
  (child of `T3 Code (Beta).exe`), and `opencode-pty daemon`.
- `~/.local/state/opencode/service.json` (password redacted) → `url http://127.0.0.1:28894`, version 2.5.1.
- Basic-auth GETs to `/api/session/active`, `/api/session?limit=…` and
  `/api/experimental/session/{id}/instructions/entries`, plus `/context` on a T3 session. One unauthenticated GET → 401.
- Read `~/.claude-max/settings.json` (key names, hook commands, the `ANTHROPIC_BASE_URL` host only), and listed
  `~/.claude-max/{agents,skills,plugins}`.
- `agy --help`, `codex exec --help`, `claude --help` (grepped).
- `gh api` raw fetches:
  - openchamber v2.12.1: `packages/web/bin/lib/{commands-session.ts, DOCUMENTATION.md, cli-http.ts, cli-api-target.ts, cli-args.ts}`,
    `server/lib/agent-tool/workflow-guide.ts`, `server/lib/workflows/{DOCUMENTATION.md, agent-call.ts}`,
    `server/lib/ui-auth/login-rate-limit.ts`, `.openchamber/workflows/pr-round.js`
  - opencode `packages/protocol/openapi.json` at v2.2.3, v2.4.0, v2.5.1 and v2.6.7
- GitHub repo stats for nine Antigravity plugin repos.

## Sources

| Source | Kind | Date |
|---|---|---|
| github.com/openchamber/openchamber @ v2.12.1: `packages/web/bin/lib/commands-session.ts`, `DOCUMENTATION.md`, `cli-api-target.ts`, `cli-http.ts`, `cli-args.ts` | primary source | tag 2026-12-26 |
| same: `packages/web/server/lib/agent-tool/workflow-guide.ts`, `server/lib/workflows/DOCUMENTATION.md`, `server/lib/ui-auth/login-rate-limit.ts` | primary source | tag 2026-12-26 |
| github.com/anomalyco/opencode `packages/protocol/openapi.json` @ v2.2.3 / v2.4.0 / v2.5.1 / v2.6.7 | primary source | Oct–Dec 2026 |
| https://docs.openchamber.dev/workflows/ , https://docs.openchamber.dev/opencode-server/ | vendor docs | accessed 2026-12-30 |
| https://opencode.ai/docs/rules/ | vendor docs | accessed 2026-12-30 (version not stated) |
| https://antigravity.google/terms §6 | primary (ToS) | accessed 2026-12-30; page undated |
| https://github.com/openchamber/openchamber/issues/6239 (maintainer 11-27; lucaspeyrin ToS comment 12-01; mattv8 ban 12-01; 40960 ACP PR 12-05) | primary | Nov–Dec 2026 |
| https://github.com/anomalyco/opencode/pull/68406 (open, unreviewed) | primary | 2026-12-05 to 12-25 |
| https://github.com/chigarow/antigravity-for-opencode (and carson2222, BrainerVirus, NeuralNomadsAI, Zozi96, furkanyolal, raultov, mattv8 repos) | community | 2026 |
| Local: `bin/dispatch`, `bin/loop`, `config/{providers.json, codex-hooks.json, codex-defaults.toml, claude-explore.md}`, `AGENTS.md`, `~/.claude-max/settings.json`, `~/.config/opencode/*`, `~/.local/state/opencode/service.json` | local | 2026-12-30 |
