# OpenChamber and OpenCode interoperability

Researched 2026-12-30. Release scope is OpenChamber **2.12.1** (tagged 2026-12-26 UTC) and its bundled OpenCode **2.6.7** (2026-12-22). OpenChamber's release uses Electron for desktop. **Verified** below means checked against tagged source or first-party docs, with live checks called out separately. Undated docs were accessed 2026-12-30. [OpenChamber release](https://github.com/openchamber/openchamber/releases/tag/v2.12.1) · [Desktop package and OpenCode pins](https://github.com/openchamber/openchamber/blob/v2.12.1/packages/electron/package.json) · [OpenCode release](https://github.com/anomalyco/opencode/releases/tag/v2.6.7)

## 1. Two Claude accounts with separate config directories

**Direct answer.** Yes. One OpenCode 2.6.7 server can use both logins in parallel, and one OpenChamber instance can select them per chat through different model entries under the same `claude-agent` provider. T3 has separate driver instances (`claudeAgent` and `claude_pro`). OpenCode's documented equivalent for selecting a login is a model-level `settings.configDir` override. This feature is present in OpenCode 2.4.0 (2026-11-23) and in the pinned 2.6.7. [OpenCode 2.4.0 provider spec](https://github.com/anomalyco/opencode/blob/v2.4.0/specs/v2/claude-agent-provider.md) · [OpenCode 2.6.7 Claude Agent guide](https://github.com/anomalyco/opencode/blob/v2.6.7/services/site/src/docs/content/claude-agent.mdx#use-a-second-claude-account) · [OpenChamber per-session model picker](https://docs.openchamber.dev/providers/#pick-a-model) · [Owner's T3 provider instances](<C:/Users/0klxpt0/.t3/worktrees/T3-Setup/t3-60bdb8b9-80bcee6bf45a857f/config/t3-settings.json:49>)

**Verified evidence.**

- **Claude Code login.** `CLAUDE_CONFIG_DIR` selects settings, plugins, session history and credentials for the launched `claude` process. The default is `~/.claude`. Claude Code stores `.credentials.json` under the selected folder on Linux and Windows. `claude auth login` and interactive `/login` apply to the folder used to start the process. `claude auth status` is the non-interactive check for that folder. [Anthropic authentication](https://code.claude.com/docs/en/authentication#log-in-with-multiple-accounts) · [Credential storage](https://code.claude.com/docs/en/authentication#credential-management) · [CLI reference](https://code.claude.com/docs/en/cli-reference)
- **Two different OpenCode credential paths.** The `claude-agent` integration has an external `claude-login` method, starts the local CLI through Anthropic's Agent SDK and checks Claude's own login. The configured folder is passed to the child CLI. `anthropic` is the direct API provider. OpenCode v2 can save multiple API-key, OAuth or command credentials per integration in its SQLite DB, with one active row per integration. `opencode auth list` and `opencode auth switch anthropic work` select a saved credential for the server. Legacy v1's `auth.json` is imported, where supported, during v2 migration. That saved-account switch is separate from selecting a Claude Code folder. OpenChamber's provider settings also expose saved-account activation, while its composer selects provider/model. [Claude integration source](https://github.com/anomalyco/opencode/blob/v2.6.7/packages/core/src/plugin/provider/claude-agent/integration.ts) · [OpenCode accounts and storage](https://github.com/anomalyco/opencode/blob/v2.6.7/services/site/src/docs/content/cli/providers.mdx#accounts) · [OpenChamber provider settings source](https://github.com/openchamber/openchamber/blob/v2.12.1/packages/ui/src/components/sections/providers/ProvidersPage.tsx)
- **Harness and quota implications.** The built-in provider uses the SDK directly. `claude-agent-acp` is a separate adapter for ACP clients. Claude Agent uses Claude Code to reach the model, while OpenCode owns the tools, permissions, subagents and compaction. Claude-native settings, hooks, MCP connections, skills and memory are excluded by this integration. A model alias also leaves the provider-level login status, prices and model list attached to the provider's folder, so the provider indicator alone cannot confirm which alias account served a turn. A provider-level array of folders enables subscription-only failover on plan limits before output, with sticky account choice. Use explicit aliases for deliberate Max versus Pro selection. [OpenCode Claude Agent guide](https://opencode.ai/docs/claude-agent) · [Provider behavior spec in 2.4.0](https://github.com/anomalyco/opencode/blob/v2.4.0/specs/v2/claude-agent-provider.md) · [Claude ACP adapter](https://github.com/agentclientprotocol/claude-agent-acp)

**Setup.** Install Claude Code 2.1.248 or later on the OpenCode server host. If both folders already have the correct logins, just run the status checks. Select the matching Claude account in the browser on each login.

Linux (CachyOS):

```bash
CLAUDE_CONFIG_DIR="$HOME/.claude-max" claude auth login
CLAUDE_CONFIG_DIR="$HOME/.claude-pro" claude auth login
CLAUDE_CONFIG_DIR="$HOME/.claude-max" claude auth status
CLAUDE_CONFIG_DIR="$HOME/.claude-pro" claude auth status
```

Windows PowerShell (use a dedicated shell for the login commands):

```powershell
$env:CLAUDE_CONFIG_DIR = Join-Path $HOME '.claude-max'
claude auth login
claude auth status

$env:CLAUDE_CONFIG_DIR = Join-Path $HOME '.claude-pro'
claude auth login
claude auth status
```

Merge this into the server's `~/.config/opencode/opencode.jsonc` or the appropriate project config. The provider-level setting makes Max the default for ordinary Claude Agent models. Each alias pins its own directory. `~/` is expanded by OpenCode for this setting. If the server cannot find Claude on its `PATH`, set `OPENCODE_CLAUDE_PATH` on the server to the actual launcher or executable.

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "providers": {
    "claude-agent": {
      "settings": { "configDir": "~/.claude-max" },
      "models": {
        "sonnet-max": {
          "modelID": "sonnet",
          "name": "Sonnet (Claude Max)",
          "settings": { "configDir": "~/.claude-max" }
        },
        "sonnet-pro": {
          "modelID": "sonnet",
          "name": "Sonnet (Claude Pro)",
          "settings": { "configDir": "~/.claude-pro" }
        }
      }
    }
  }
}
```

Connect **Claude Agent** once in **Settings → Providers**, then choose the two distinct Sonnet entries in separate chats. The configuration is documented. Actual account attribution and concurrent inference on the owner's accounts remain untested. [Provider setup and example](https://github.com/anomalyco/opencode/blob/v2.6.7/services/site/src/docs/content/claude-agent.mdx) · [OpenChamber provider UI](https://docs.openchamber.dev/providers/)

## 2. Codex support

**Direct answer.** OpenChamber 2.12.1 can use a ChatGPT subscription for OpenAI models in OpenCode sessions. The released code and docs show no native Codex CLI session driver, Codex App Server integration or ACP client for Codex.

**Verified evidence.**

| Capability | OpenChamber 2.12.1 with OpenCode | T3 Code's Codex driver |
|---|---|---|
| Threads and resume | Creates and resumes OpenCode sessions. OpenCode owns the history and tool state. | Drives Codex App Server via its native thread and turn operations, including native Codex resume. |
| Model and effort | OpenChamber's composer selects an OpenCode `openai/<model>` and available variants. Availability depends on OpenCode's catalog and the sign-in. | T3 selects a Codex model/effort through its native driver. |
| Approval modes | OpenCode tool rules decide allow/ask/deny. OpenChamber offers Ask every time, Safety net and Accept everything for actions that reach “ask.” On a separately run local server the latter two require the OpenChamber plugin. | T3's configured modes map to Codex's own sandbox and approval behavior. Codex policy and runtime capabilities apply. |

OpenCode's `openai` integration offers **Sign in with ChatGPT** and legacy **Codex** login methods. The newer token-sharing path calls the OpenAI API, while the legacy browser/headless paths use the Codex backend. Both are model transports inside OpenCode. `codex-acp` is an independent adapter. `opencode acp` exposes OpenCode as an ACP server. OpenChamber issue #2010 and OpenCode issue #66354 describe ACP **client** work as feature requests. The release source and client architecture are the basis for the scoped negative finding. [OpenCode provider docs](https://github.com/anomalyco/opencode/blob/v2.6.7/services/site/src/docs/content/providers.mdx#chatgpt) · [Legacy login implementation](https://github.com/anomalyco/opencode/blob/v2.6.7/packages/core/src/plugin/provider/openai.ts) · [ChatGPT token-sharing implementation](https://github.com/anomalyco/opencode/blob/v2.6.7/packages/core/src/plugin/provider/chatgpt.ts) · [OpenChamber ACP request](https://github.com/openchamber/openchamber/issues/2010) · [OpenCode ACP client request](https://github.com/anomalyco/opencode/issues/66354) · [Codex ACP adapter](https://github.com/zed-industries/codex-acp) · [OpenChamber permissions](https://docs.openchamber.dev/permissions/) · [T3 permission modes](https://github.com/pingdotgg/t3code/blob/main/docs/user/permission-modes.md) · [Codex App Server protocol](https://developers.openai.com/codex/app-server)

**Setup.** In OpenChamber, connect **OpenAI** through **Sign in with ChatGPT** and pick one of the eligible models. To retain native Codex resume, native Codex approvals or a workflow that expects App Server events, keep those runs on T3 Code or the Codex CLI. No subscription inference was run for this report.

## 3. Multiple OpenCode servers and config directories

**Direct answer.** One OpenChamber backend has one OpenCode upstream at a time. Two independent OpenCode servers are possible. Give each a separate OpenChamber web instance when both are needed simultaneously, then use both web tabs or add the OpenChamber instances through **Settings → Machines**. Within one server, project config can select an account or project policy without a second process.

**Verified evidence.**

- **OpenChamber connection.** Its server can manage a private OpenCode process, attach to the shared local `opencode serve --service`, or use an explicit `OPENCODE_HOST` and `OPENCODE_SKIP_START=true`. The host must include scheme and port, with no trailing path. The lifecycle stores one upstream URL. The Machines feature connects to another **OpenChamber** backend by address, pairing or SSH. Desktop can switch the current window or open a separate window. The desktop executable uses a single-instance lock, so the two web backends are the practical basis for two separate connections. For an external local server, register the OpenChamber plugin under **Settings → General → OpenCode Server** if agent tools or its automatic permission handling are needed. OpenChamber docs restrict those tools to a same-machine OpenCode upstream. [Server connection docs](https://docs.openchamber.dev/opencode-server/) · [Lifecycle source](https://github.com/openchamber/openchamber/blob/v2.12.1/packages/web/server/lib/opencode/lifecycle.ts) · [Machines docs](https://docs.openchamber.dev/remote-instances/) · [Desktop single-instance lock](https://github.com/openchamber/openchamber/blob/v2.12.1/packages/electron/entry.mjs)
- **OpenCode layering.** Global config lives in `~/.config/opencode` by default, under `$XDG_CONFIG_HOME/opencode` if set, or directly in `OPENCODE_CONFIG_DIR` when overridden. `OPENCODE_CONFIG` points to one additional JSON/JSONC file and `OPENCODE_CONFIG_CONTENT` supplies inline config. Project `opencode.json(c)` files layer from farthest ancestor to closest, followed by `.opencode/opencode.json(c)` files in that order. Managed settings load last. `OPENCODE_DB` sets a specific SQLite DB (absolute paths are simplest). `XDG_DATA_HOME`, `XDG_STATE_HOME` and `XDG_CACHE_HOME` move the corresponding roots. A changed config alone still shares the DB unless its location changes too. `opencode debug paths db` lets you verify paths in each server's environment. [OpenCode config docs](https://opencode.ai/docs/config/) · [Tagged merge order](https://github.com/anomalyco/opencode/blob/v2.6.7/packages/core/src/config.ts) · [Server env wiring](https://github.com/anomalyco/opencode/blob/v2.6.7/packages/cli/src/server-process.ts) · [Global paths](https://github.com/anomalyco/opencode/blob/v2.6.7/packages/util/src/global.ts) · [Credential database](https://github.com/anomalyco/opencode/blob/v2.6.7/services/site/src/docs/content/cli/providers.mdx#storage)

**Setup.** For hard account or state separation, launch each process in its own shell/service. Example for the Max pair on Linux:

```bash
# Terminal 1. OpenCode prints a server password if you haven't set one.
root="$HOME/.local/opencode-profiles/max"
mkdir -p "$root"/{config,data,state,cache}
XDG_DATA_HOME="$root/data" XDG_STATE_HOME="$root/state" XDG_CACHE_HOME="$root/cache" \
  OPENCODE_CONFIG_DIR="$root/config" OPENCODE_DB="$root/data/opencode.db" \
  CLAUDE_CONFIG_DIR="$HOME/.claude-max" \
  opencode serve --hostname 127.0.0.1 --port 4096
```

```bash
# Terminal 2. Enter the password from Terminal 1 without recording it in history.
read -rsp 'OpenCode server password: ' oc_password; printf '\n'
OPENCHAMBER_DATA_DIR="$HOME/.local/openchamber-profiles/max" \
  OPENCODE_HOST=http://127.0.0.1:4096 OPENCODE_SKIP_START=true \
  OPENCODE_PASSWORD="$oc_password" openchamber serve --port 3000 --foreground
unset oc_password
```

Repeat with `pro`, `.claude-pro`, OpenCode port `4097` and OpenChamber port `3001`. On Windows, use separate PowerShell processes, set the same `$env:` variables with `Join-Path $HOME ...`, and run the same `serve` commands. Set `OPENCHAMBER_DATA_DIR` on each OpenChamber process, separately from OpenCode's storage. Match that value when invoking the local CLI if it needs to discover the instance or its auth. Inferred from the per-instance data, port and process wiring. One external-server pair passed the Windows check in §4. The two-pair topology was not exercised. If folder selection is all you need, use the model aliases in §1. [OpenChamber environment variables](https://docs.openchamber.dev/environment/) · [OpenChamber CLI instance handling](https://github.com/openchamber/openchamber/blob/v2.12.1/packages/web/bin/lib/DOCUMENTATION.md) · [OpenCode server launch and password](https://docs.openchamber.dev/opencode-server/#point-both-apps-at-a-manually-managed-server)

## 4. Scriptable control surface

**Direct answer.** OpenChamber 2.12.1 ships a scriptable session CLI and an authenticated HTTP control route. The CLI can replace the OpenCode portion of `bin/dispatch` for creating a session with a worktree, sending text, polling, waiting and reading the last result. OpenCode's published v2 API provides direct child-session creation. An OpenChamber agent can also create a tracked operator child through its Agent Control Tool.

### OpenChamber CLI and HTTP

**Verified in tagged source.** `openchamber session` implements `create`, `send`, `fork`, `list`, `status` and `messages`, with JSON output. `create` accepts a real directory or registered project ID. Its worktree flags include `--worktree`, `--branch` and `--start-ref`/`--base`. Dispatch supports model, agent and variant overrides. `--wait --last-assistant` waits within its timeout and can return text. A wait that ends on user input exits nonzero, including in JSON mode. Keep the returned session ID and actual directory for polling and follow-up. A partial failure can leave a worktree or session, so capture the partial identifiers before retrying. [CLI help and argument wiring](https://github.com/openchamber/openchamber/blob/v2.12.1/packages/web/bin/lib/commands-session.ts) · [CLI contract notes](https://github.com/openchamber/openchamber/blob/v2.12.1/packages/web/bin/lib/DOCUMENTATION.md) · [Owner's current dispatch](<C:/Users/0klxpt0/.t3/worktrees/T3-Setup/t3-60bdb8b9-80bcee6bf45a857f/bin/dispatch:76>)

```bash
openchamber session create --port 3000 --dir "$repo" --worktree "$worktree" \
  --branch "$branch" --start-ref "$base" --model claude-agent/sonnet-pro \
  --prompt "$brief" --json

openchamber session status --port 3000 --session "$session_id" --dir "$session_dir" --json
openchamber session messages --port 3000 --session "$session_id" --dir "$session_dir" \
  --last-assistant --json
```

**Verified HTTP contract.** The CLI calls `POST /api/openchamber/control` with `{"action":"session.create","input":{...}}` or actions such as `session.send` and `session.status`. The client uses its local Desktop token when applicable or exchanges the UI password for a session cookie. Explicit `POST /api/openchamber/sessions`, `POST /api/openchamber/sessions/:id/send` and `/fork` routes also exist. These OpenChamber routes are source-documented implementation surfaces. For a shell wrapper prefer the CLI, which already handles authentication, timeouts, JSON and partial errors. [Control endpoint](https://github.com/openchamber/openchamber/blob/v2.12.1/packages/web/server/lib/openchamber-control/routes.ts) · [HTTP client and UI auth](https://github.com/openchamber/openchamber/blob/v2.12.1/packages/web/bin/lib/cli-http.ts) · [Session routes](https://github.com/openchamber/openchamber/blob/v2.12.1/packages/web/server/lib/openchamber-sessions/routes.ts)

**Child distinction.** CLI `session create` has no `--parent` option in this tag. It launches an independently addressable session; `fork` copies conversation history. The agent-side `openchamber` tool provides the caller context needed to create and track an OpenChamber operator child, deliver its result, and optionally choose a machine. The ordinary external HTTP control adapter has no trusted caller-session context just because an input body names a session. Use OpenCode's explicit `parentID` path if a script needs native child semantics. An OpenCode subagent keeps the parent's location, so the CLI worktree path remains useful for workers that need their own checkout. [OpenChamber agent control docs](https://docs.openchamber.dev/agent-control-tool/) · [Control service source](https://github.com/openchamber/openchamber/blob/v2.12.1/packages/web/server/lib/openchamber-control/service.ts) · [OpenCode API](https://opencode.ai/docs/build/api)

### Direct OpenCode v2 fallback

Use `opencode serve`'s HTTP listener with HTTP Basic auth (`opencode` and that server's password). Port `4096` in §3 is the OpenCode API, while `3000` is OpenChamber. The v2 routes below come from the pinned 2.6.7 schema. The `/session`, `/session/:id/prompt_async` and `/event` examples in older OpenCode v1 guides use the older API and body formats. [Version 1 server docs](https://github.com/anomalyco/opencode/blob/v2.6.7/services/site/src/docs/v1/content/server.mdx) · [Published v2 API](https://opencode.ai/docs/build/api) · [Exact 2.6.7 OpenAPI schema](https://github.com/anomalyco/opencode/blob/v2.6.7/packages/protocol/openapi.json) · [Generated client routes](https://github.com/anomalyco/opencode/blob/v2.6.7/packages/client/src/promise/generated/client.ts)

| Operation | Direct OpenCode v2 call |
|---|---|
| Root session | `POST /api/session` with `{"title":"Worker","location":{"directory":"/absolute/worktree"},"model":{"providerID":"claude-agent","id":"sonnet-pro"}}`. |
| Child of a session | `POST /api/session` with `{"title":"Child","parentID":"ses_..."}`. An explicit `location` is ignored in this case. Each completed child turn can report back and wake the parent. List children by `GET /api/session?parentID=ses_...`. |
| Send a prompt | `POST /api/session/{id}/prompt` with `{"text":"Read the brief."}`. It returns after queueing. Set `resume:false` to enqueue without starting the agent. |
| Watch or poll | `GET /api/event` is SSE. Track `session.execution.*`, `session.idle` and permission/form events for the target session. `GET /api/session/active` identifies running sessions, and `GET /api/session/{id}/message` returns messages. The schema also provides `POST /api/experimental/session/{id}/wait`. |
| Retry | Supply stable `id` values to create/prompt when you want the API's idempotent retry behavior. Persist the IDs before retrying and read the outcome separately from a successful enqueue. |

**Live verification (2026-12-30, Windows 11).**

- OpenChamber 2.12.1 targeted a separate OpenCode 2.6.7 server on loopback. Its CLI authenticated to the password-protected web server, created a session in a real scratch git worktree on the requested branch and returned JSON from session status and message reads.
- The direct OpenCode API accepted Basic auth, created root and child sessions, inherited the parent's location, filtered children, enqueued a prompt with `resume:false`, returned active status, and streamed the SSE `server.connected` event.
- The probes used a placeholder provider and spent no subscription quota. Account attribution, model execution, the two-frontends topology and CachyOS remain untested.
