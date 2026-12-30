# OpenChamber vs T3 Code — OpenChamber Dossier (as of Dec 30, 2026)

## What is OpenChamber, who makes it, license, price, and what is Private Relay?

### Takeaway
OpenChamber is a free, MIT-licensed, open-source "agentic development environment" (workspace/GUI layer) built on top of the OpenCode agent by Bohdan Triapitsyn (DevOps Team Lead at GoDaddy, Lviv) with co-founder Denis Dybsky; ~14.2k GitHub stars, v2.12.1 released Dec 26, 2026. Private Relay is its first-party, end-to-end-encrypted remote-access channel (outbound connection, no open port) used to reach an instance from phones/browsers remotely.

### Cited Findings
- OpenChamber describes itself as "an open-source agentic development environment" that "keeps your agents' work in one place and runs on the models you already use" — [openchamber.dev](https://openchamber.dev/); llms.txt calls it "open-source... MIT-licensed and free; you pay only your model provider. It is an independent project, not affiliated with the OpenCode team" — [openchamber.dev/llms.txt](https://openchamber.dev/llms.txt)
- GitHub repo `openchamber/openchamber`: MIT license, ~13.6k–14.2k stars (site showed 13,619 stars/602 issues Aug-era; 14,165 stars/768 open issues on repo fetch Dec 2026), 1.6–1.7k forks, created 2025-09-11, default branch `main`, homepage openchamber.dev — [github.com/openchamber/openchamber](https://github.com/openchamber/openchamber)
- Current version: v2.12.1 released Dec 26, 2026 ("Faster sessions, smoother scrolling"); 2.12.0 Dec 24; 2.11.2 Dec 22; the site notes releases are "built every night from main, expect rough edges" — [openchamber.dev/download](https://openchamber.dev/download/); [openchamber.dev changelog](https://openchamber.dev/changelog/)
- Founder: Bohdan Triapitsyn (btriapitsyn), Founder @ openchamber.dev and Technical Lead at GoDaddy, Lviv, Ukraine; company size 1–10 (LinkedIn lists 2 employees: Denis Dybsky co-founder, Poland/Ukraine split); Triapitsyn is by far the top contributor (6,691 contributions vs next 771) — [LinkedIn](https://linkedin.com/in/btryapitsyn); [LinkedIn company page](https://linkedin.com/company/openchamber-dev); [Shadowgraph profile](https://shadowgraph.io/developers/btriapitsyn); [GitHub contributors](https://github.com/openchamber/openchamber)
- Origin story (founder's pinned X post, May 2026): started as a fan-made UI because he didn't want to live in the OpenCode TUI; "grew into its own thing"; repo originally at github.com/btriapitsyn/openc… — [Nitter mirror of @openchamber_dev](https://nitter.rdrama.net/openchamber_dev); original repo link in the same post points at `github.com/btriapitsyn/openchamber`
- Price: free, MIT-licensed; monetization is donation via Patreon; no hosted tier mentioned ("Requires... you run on your own machines") — [enjoy.dev comparison](https://enjoy.dev/blog/opencode-gui/); [openchamber.dev footer (Patreon link)](https://openchamber.dev/)
- Enterprise mode: not a separate edition — a `policy.json` dropped in an admin-only folder (`/etc/openchamber/` on Linux, `C:\ProgramData\OpenChamber\` on Windows) locks down tunnels, relay (self-hosted only), local-only binding, extension install sources, and notification/update telemetry — [openchamber.dev/llms.txt](https://openchamber.dev/llms.txt); [openchamber.dev/enterprise](https://openchamber.dev/enterprise/)
- Private Relay: pair a device with a one-time QR code; the instance keeps an outbound connection to the relay and the relay forwards traffic it cannot decrypt (E2E encrypted, no incoming ports, revocable per-device tokens, starts/stops on demand). Alternatives: direct/LAN, Cloudflare/ngrok tunnels, SSH — [openchamber.dev/llms.txt](https://openchamber.dev/llms.txt); [docs: Private Relay](https://docs.openchamber.dev/private-relay/)
- Privacy claim: "OpenChamber does not collect project names, paths, prompts, code, diffs or session content" — [openchamber.dev/llms.txt](https://openchamber.dev/llms.txt)

### Inferences
- Single-maintainer risk is real: an August 2026 third-party review flagged "single-maintainer architecture" (bus factor), though the blog/bylines now show a small team (Triapitsyn, Dybsky, plus contributors) — [aireiter.com review](https://aireiter.com/blog/openchamber-review)
- The vendor blog is heavily SEO-authored (many "OpenChamber Team" comparison posts, 30–70 min each, including comparison posts against T3 Code itself), so OpenChamber-authored comparisons should be read skeptically — [openchamber.dev/blog](https://openchamber.dev/blog/)

### Gaps
- Exact first public release date/name and full version history before v2.x not pinned down (repo created Sep 11, 2025; v1.18.1 was Aug 4, 2026; v1.19.0 shipped ~April 2026 per a user blog — inconsistent ordering suggests the versioning restarts or the Aug/Apr dates refer to different tracks; noted as conflicting).

## Architecture: GUI over OpenCode or its own runtime? Which agents does it run?

### Takeaway
OpenChamber is a workspace/control layer over OpenCode, not a competing agent runtime: it "does zero code generation" and inference goes through configured OpenCode providers. It bundles/starts its own OpenCode server, and can also attach to an existing OpenCode server via `OPENCODE_HOST`/`OPENCODE_SKIP_START`. Primary agent is OpenCode; Claude Code is supported as a provider via the official Claude Agent SDK on top of the user's local `claude` CLI. No first-class Codex/Cursor/Antigravity harness support (those reach it, if at all, as OpenCode providers/custom endpoints).

### Cited Findings
- "OpenChamber uses OpenCode to run coding agents... chosen because it is open source, has a solid API, and is easy to extend. OpenChamber handles the rest of the workflow" — [GitHub README](https://github.com/openchamber/openchamber)
- Built in TypeScript with a Rust shell (Tauri) for desktop; "OpenChamber itself does zero code generation; all inference runs through your configured OpenCode providers" — [aireiter.com review, Aug 2026](https://aireiter.com/blog/openchamber-review)
- Desktop and web apps bundle/ship the matching OpenCode (server) install; only the VS Code extension and the plain web CLI require an installed OpenCode CLI on PATH — [openchamber.dev/download](https://openchamber.dev/download/); [docs: Install](https://docs.openchamber.dev/install/)
- Attach to an existing OpenCode server: `OPENCODE_HOST=http://localhost:4096 OPENCODE_SKIP_START=true openchamber` — [openchamber.dev/llms.txt](https://openchamber.dev/llms.txt)
- Claude Code support: "Already use Claude Code? Connect your local CLI through Claude Agent" (`claude-agent` provider in Settings → Providers, uses Claude Pro/Max plan through the Claude Code CLI, "no API keys") — [docs home](https://docs.openchamber.dev/); [docs: Integrations](https://docs.openchamber.dev/integrations/)
- Claude Code integration history: started as the `@openchamber/opencode-claude` OpenCode plugin (local proxy on 127.0.0.1 → Claude Agent SDK → `claude` CLI; OpenCode tools replace Claude's built-ins; one Claude session per chat to keep prompt cache warm); now ARCHIVED because "OpenCode 2.2.3 and later support Claude Code natively" — [github.com/openchamber/opencode-claude](https://github.com/openchamber/opencode-claude/); [npm @openchamber/opencode-claude](https://www.npmjs.com/package/@openchamber/opencode-claude)
- Provider sign-ins are stored by OpenCode, not OpenChamber, so they're shared with the OpenCode CLI; per-project settings override personal — [docs: Providers](https://docs.openchamber.dev/providers/)
- Custom/OpenAI-compatible providers (gateways, Ollama, LiteLLM) are first-class: provider ID, base URL, key or `{env:VAR}`, model IDs, per-model reasoning levels, custom headers, mTLS client certs (OpenCode 2.3.0+) — [docs: Providers](https://docs.openchamber.dev/providers/)
- Contrast with T3 Code: T3 Code drives many harnesses (Codex, Claude Code, Cursor, Grok Build, OpenCode, Antigravity, Kiro, Pi, Muse Code, fx + ACP registry) via its own control plane; OpenChamber runs only OpenCode (+ Claude Agent) — [enjoy.dev comparison](https://enjoy.dev/blog/opencode-gui/); [docs.openchamber.dev vs T3 (community comparison)](https://aitoolgarage.com/compare/openchamber-vs-t3code)
- 2.0 milestone: "OpenChamber 2.0.0 moves to OpenCode 2" — skills, agents, MCP servers and config hot-reload on save; plugins can bring whole features; shipped web search, Code Mode, plugin status, stats page (Sep 23, 2026) — [openchamber.dev/blog/opencode-v2](https://openchamber.dev/blog/opencode-v2/)

### Inferences
- For the owner's setup: Codex CLI, Antigravity Gemini, and OpenCode Go would all flow through OpenCode provider config (Go via OpenCode subscription, custom endpoints for local Strata), not through native harness integration. Codex/Claude/Antigravity as *harnesses* is where T3 Code still wins.
- The owner's existing Strata provider (OpenAI-compatible on port 8080) would map directly to OpenChamber's Custom provider support.

### Gaps
- No explicit docs found on whether the OpenChamber web/desktop can run *Codex CLI as a harness* (as opposed to Codex models via OpenCode); community posts say it's OpenCode-only harness, but a Dec 2026 native "Claude Agent" provider is the only second harness confirmed.

## Features (threads, worktrees, git, MCP, skills, providers, sync, headless, API)

### Takeaway
Feature-rich and clearly aimed at multi-agent orchestration: worktree-isolated sessions, up to 5-model Multi-run with Fusion, Session Goals with an independent auditor, scheduled/cron tasks, lead agents that spawn/steer subagents, GitHub/GitLab/Linear issue→session, diff walkthroughs, MCP + skills + 160-integration catalog, and same-instance sync across desktop/web/VS Code/iOS/Android. Headless server mode is real (`openchamber` CLI with UI password, systemd/Task Scheduler service, LAN/tunnel/relay). Automation surface: CLI + extensions SDK + Host API, but no documented public REST control API for external dispatch found.

### Cited Findings
- Sessions/projects: chat per project, branch sessions into worktrees, tool output/diffs/terminal beside chat — [openchamber.dev/llms.txt](https://openchamber.dev/llms.txt); docs pages exist for [Worktree Sessions](https://docs.openchamber.dev/worktrees/), [Chats](https://docs.openchamber.dev/chats/)
- Multi-run: one prompt to up to five models, each in its own session and optionally its own worktree/branch; keep best or **Fusion**-combine strongest parts into a new session — [GitHub README](https://github.com/openchamber/openchamber); [aireiter review](https://aireiter.com/blog/openchamber-review)
- Session Goals: give a session a finish line; OpenChamber checks the result after every turn via "an independent auditor" and keeps the agent working until done/blocked/budget; continues after app close — [GitHub README](https://github.com/openchamber/openchamber); [openchamber.dev](https://openchamber.dev/)
- Scheduled tasks: run a prompt once, daily, weekly, or cron; can be goals; docs page [Scheduled Tasks](https://docs.openchamber.dev/scheduled-tasks/) — [GitHub README](https://github.com/openchamber/openchamber)
- Delegation/orchestration: "Leads" — a lead takes charge of an area, coordinates sessions, checks work, decides next steps; roadmap item "Workflows and Session Control: an agent starts, messages and follows other sessions, and fans a large task out to many agents in a background workflow" (Shipped) — [openchamber.dev](https://openchamber.dev/); [openchamber.dev/roadmap](https://openchamber.dev/roadmap/); docs pages [Leads](https://docs.openchamber.dev/leads/), [Workflows](https://docs.openchamber.dev/workflows/), [Agent Control Tool](https://docs.openchamber.dev/agent-control-tool/) (agent-facing tool for session control)
- Git/GitHub/GitLab: full git sidebar (stage/commit/push), PR create/merge, start session from issue/PR, send failed CI checks or review comments back to agent, answer review threads; GitLab first-class (issues + MRs); Linear integration; issues/PRs board — [GitHub README](https://github.com/openchamber/openchamber); [openchamber.dev/roadmap](https://openchamber.dev/roadmap/)
- Changes Walkthrough: AI-guided tour of large diffs, grouped/reordered into steps ("explains and orders; it does not judge") — [openchamber.dev/llms.txt](https://openchamber.dev/llms.txt)
- MCP + skills: MCP servers, Skills, Skills Catalog, and an Integrations Catalog of 160+ services (Linear, Figma, Sentry, Supabase, Notion...) that one-click installs a service's MCP server plus skills; sign-in stored on the server, shared by web/desktop/paired phone — [openchamber.dev/llms.txt](https://openchamber.dev/llms.txt); [docs: Integrations](https://docs.openchamber.dev/integrations/); docs pages [MCP Servers](https://docs.openchamber.dev/mcp/), [Skills](https://docs.openchamber.dev/skills/)
- Model selection: per-session model picker in the message bar; per-agent default model; Auto Model Routing (shipped: cheap classifier picks model per message; earlier "Jev" experiment) — [docs: Providers](https://docs.openchamber.dev/providers/); [openchamber.dev/roadmap](https://openchamber.dev/roadmap/); [blog: Jev model routing](https://openchamber.dev/blog/jev-model-routing/)
- Usage/cost: provider limits (Claude 5-hour/7-day, Codex weekly, Gemini weekly, OpenCode Go, OpenRouter credits), token use and cost per session displayed — [openchamber.dev](https://openchamber.dev/); docs [Usage & Quotas](https://docs.openchamber.dev/usage/)
- Multi-device: Desktop (macOS/Windows/Linux, multi-window, Mini Chat, remote machines, SSH, native notifications), Web/PWA, VS Code extension (also Cursor/Windsurf/Trae via OpenVSX), iOS TestFlight + Android APK (public beta; "phones run no agents themselves") — [openchamber.dev/download](https://openchamber.dev/download/); [docs: Mobile](https://docs.openchamber.dev/mobile/)
- Headless/server: `openchamber` CLI serves the UI (default port 3000), `--port`, `--lan`, `--ui-password`/`OPENCHAMBER_UI_PASSWORD`, `openchamber startup enable` (launchd/systemd --user/Task Scheduler), `status`, `logs`, `update`, `stop`, `tunnel start --provider cloudflare`, `connect-url --qr/--relay` — [openchamber.dev/llms.txt](https://openchamber.dev/llms.txt)
- Browser + PWA server needs Node.js ≥ 24.14; install via `curl -fsSL https://openchamber.dev/install | bash` or `npm i -g @openchamber/web` — [openchamber.dev/download](https://openchamber.dev/download/)
- Extensions/SDK: right-rail panels built with an npm SDK (full-screen pages, chat blocks, commands, menus, settings, custom Git host/issue tracker); Host API documented — [openchamber.dev/roadmap](https://openchamber.dev/roadmap/); [docs: SDK](https://docs.openchamber.dev/sdk/); [docs: Host API](https://docs.openchamber.dev/sdk/host/)
- Project knowledge (notes/todos/plans agents read/update), Project Actions, Magic Prompts, commands, snippets; encrypted push notifications on mobile; voice input — [openchamber.dev/llms.txt](https://openchamber.dev/llms.txt)
- Browser panel/Preview: open your app beside chat, point at an element to send agent its screenshot/styles/errors; desktop browser has logins/hot reload/devtools; Browser Use shipped (agents click through and verify own work) — [GitHub README](https://github.com/openchamber/openchamber); [openchamber.dev/roadmap](https://openchamber.dev/roadmap/)

### Inferences
- Compared to the owner's T3 Code + `agent-usage` dispatch pipeline: OpenChamber replaces the GUI/thread/worktree layer with built-in equivalents (multi-run ≈ dispatch-to-worktrees; leads/workflows ≈ orchestrator; scheduled tasks ≈ cron), but the owner's custom provider routing CLI and SQLite stats recording would need rethinking — OpenChamber stores sessions inside OpenCode, and no export/stats DB is documented.
- No documented REST API for programmatically starting sessions found in the sources (the SDK is for UI extensions; the Agent Control Tool is for agents inside sessions) — a real gap for headless scriptable dispatch, though the web instance + SSE could potentially be reverse-engineered like T3 Code's server.

### Gaps
- No public REST/HTTP API documentation for starting/steering sessions from outside (scripted dispatch) found — only CLI, extensions Host API, and the agent-facing control tool.
- Account/Settings Sync is still "in progress" on the roadmap, so cross-device settings follow is not yet shipped — [openchamber.dev/roadmap](https://openchamber.dev/roadmap/)
- Isolated Workspaces (container/K8s per session) is in progress, not shipped.

## Maturity: releases, issues, Windows quality, known limitations

### Takeaway
Fast-moving and popular (~14k stars, nightly builds, near-daily releases) but with the classic single-maintainer rapid-iteration pain: hundreds of open issues (602→768 during late 2026), users reporting ~a release a day moving UI around, chat/SSE reliability incidents, weak file matcher, clunky editor and terminal quirks. Windows has first-class builds (x64 + arm64, winget) but at least one documented Windows SSE breakage report. Mobile apps are beta; phone apps are remotes only.

### Cited Findings
- Version history anchors: repo created Sep 11, 2025; v1.18.1 Aug 4, 2026 (Aug review); ~v1.19.0 released April 2026 per user blog (conflicting with Aug v1.18.1 — see Gaps); v2.0.0 Sep 23, 2026 (OpenCode 2 move); v2.3.3 around mid-Dec per a user who went 2.0.1→2.3.3 "in three weeks — almost a release a day"; v2.8.1 Nov 26, 2026 (commit); v2.12.1 Dec 26, 2026 — [aireiter review](https://aireiter.com/blog/openchamber-review); [blog.opencode-v2](https://openchamber.dev/blog/opencode-v2/); [blog.tomrochette.com six months](https://blog.tomrochette.com/six-months-with-openchamber/index.md); [blog.ruixe.net](https://blog.ruixe.net/en/posts/openchamber-experience/index.md); [GitHub commits](https://github.com/openchamber/openchamber/commits?author=btriapitsyn)
- Open issues: 602 (site API snapshot) and 768 (repo page, late Dec 2026) — [openchamber.dev](https://openchamber.dev/); [github.com/openchamber/openchamber](https://github.com/openchamber/openchamber)
- Heavy-user account (tomrochette, daily use since Feb 8, v1.19 era): 99 issues opened, 29 PRs merged; gripe list = terminal sessions close on their own, Linux terminal sidebar sometimes blank, clunky built-in editor vs VS Code, weak project dropdown filtering, bad `@` file matcher; chat reliability issues (messages blocking during worktree creation, OpenChamber↔OpenCode connection drops, OpenCode regressions surfacing downstream) — [blog.tomrochette.com/six-months-with-openchamber](https://blog.tomrochette.com/six-months-with-openchamber/index.md)
- Ruixe blog (Dec 2026, v2.3.3): features hard to discover (goals behind a crosshair icon, scheduled tasks at sidebar top); iteration speed moves UI constantly; "only supports one harness, OpenCode — community compares it with Paseo/Conductor that mix Claude Code/Codex/OpenCode" — [blog.ruixe.net](https://blog.ruixe.net/en/posts/openchamber-experience/index.md)
- August 2026 review (aireiter, v1.18.1): single-maintainer bus-factor risk; not an IDE; mobile beta; Reddit-reported pain "switching between different agents on mobile proved difficult"; Linux FUSE dependency (`libfuse.so.2`) for AppImage-era builds — [aireiter.com](https://aireiter.com/blog/openchamber-review)
- Windows: downloads for x64 and arm64 + `winget install OpenChamber.OpenChamber`; enterprise policy path `C:\ProgramData\OpenChamber\`; startup service via Task Scheduler — [openchamber.dev/download](https://openchamber.dev/download/); [openchamber.dev/llms.txt](https://openchamber.dev/llms.txt)
- Windows bug report (Apr 2026): SSE event stream dropping, UI frozen until manual refresh on Windows/Firefox localhost, with 404s reading local config files after an update — [Reddit snapshot via sentinel-team.org](https://reddit.sentinel-team.org/posts/1sbxpuy/snapshots/2026-04-09T18%3A03%3A27.901878Z)
- Mobile: iOS public beta via TestFlight, Android nightly APK from releases (canary); "phone apps run no agents themselves. They connect to OpenChamber on your computer" — [openchamber.dev/download](https://openchamber.dev/download/)

### Inferences
- Windows support looks structurally fine (native builds, winget, service manager) but the SSE/realtime-update class of bugs has hit Windows users; combined with 600–770 open issues, expect rough edges similar to the owner's T3 Code nightly experience.
- The owner's `statev2.sqlite`-style run-stats recording has no documented OpenChamber equivalent; OpenChamber has an in-app Stats page (added with 2.0) but no exported stats DB mentioned.

### Gaps
- No systematic Windows-specific quality signal (e.g., issue counts labeled Windows) found.
- Full release history / first release date not enumerated (only anchors above).
- The v1.18.1 (Aug 2026, aireiter) vs v1.19.0 "released today" (tomrochette, posted after 6 months of daily use since Feb 8) dating is internally inconsistent — one of the two blog dates or version numbers may be misreported; treat exact early-version chronology as unverified.

## Community feedback (HN, Reddit, X, blogs)

### Takeaway
Sentiment is strongly positive for its niche: HN thread Aug 9, 2026 got 190 points/93 comments; an aggregator counted 26 recommend vs 6 criticize across 34 HN opinions (Nov 2025–Oct 2026). Praised for mobile use, sidebar organization, carrying OpenCode config, and fewer bugs than T3 Code. Criticized for OpenCode-only lock-in, feature creep, 50+ npm dependencies, scroll hijacking, memory leaks, and "packaged web app" desktop. X users explicitly ranked it above T3 and other orchestrators.

### Cited Findings
- HN launch thread "OpenChamber: An Agentic Development Environment" — 190 points, 93 comments, Aug 9, 2026 — [news.ycombinator.com/item?id=49233448](https://news.ycombinator.com/item?id=49233448)
- HackerApproved aggregation: 34 people gave opinions Nov 2025–Oct 2026: 26 recommend, 2 mixed, 6 criticize; ranked 17 of 43 coding agents by recommenders — [hackerapproved.com/p/openchamber](https://hackerapproved.com/p/openchamber/)
- Praise: "If you're happy with OpenCode as the harness, OpenChamber is great" (azuanrb); "carries over my OpenCode configuration" (vs OpenWebUI); mobile/commuting use ("I frequently use openchamber on the go. It's very good at this"); sidebar organization praised; "the real game-changer that caused me to switch back to OpenCode" (Oct 2, 2026) — [hackerapproved.com](https://hackerapproved.com/p/openchamber/); [HN thread](https://news.ycombinator.com/item?id=49233448)
- T3 Code head-to-head on HN: in the "Why use this over T3 Code?" thread, polski-g: "It has less bugs than T3 Code" — [news.ycombinator.com/item?id=49234395](https://news.ycombinator.com/item?id=49234395)
- Criticism: azuanrb prefers Paseo for mixed harness+model combos; 0xbadcafebee: "another clone of Conductor… serious amount of feature creep... on OpenCode SDK only"; dakiol: "over 50 npm dependencies... is anyone running this on their main machines?"; Squarex: memory leaks forcing MacBook reboots; two complaints of scroll hijacking; "Desktop app, aka packaged Web" — [HN thread](https://news.ycombinator.com/item?id=49233448); [hackerapproved.com](https://hackerapproved.com/p/openchamber/)
- X praise (quoted on openchamber.dev homepage — vendor-selected): @viniafreire: tried Synara, T3, Orca, Capy, Emdash, Zeron, Dray, Acpira — "none of them is as complete and adaptable as @openchamber_dev"; @NihilSineTheo: "run agents from my phone, remotely on my server... INSANELY good"; @1un4rPunk: only orchestrator tool that "felt natural and logical" — [openchamber.dev](https://openchamber.dev/)
- Comparison-site take (aitoolgarage, low-authority SEO site but consistent with others): OpenChamber better for single-place agent management + multi-model comparison; T3 Code better for multi-vendor agents (Claude/Codex/Cursor/Antigravity) from one UI — [aitoolgarage.com](https://aitoolgarage.com/compare/openchamber-vs-t3code)
- Reddit: sparse direct OpenChamber coverage found; main signals are the Windows SSE bug thread (Apr 2026) and the mobile session-switching complaint cited via TermBridge/aireiter; OpenChamber's own complaint study notes the product name appears in only ~7 Reddit complaint posts/year — too few to measure — [sentinel-team.org snapshot](https://reddit.sentinel-team.org/posts/1sbxpuy/snapshots/2026-04-09T18%3A03%3A27.901878Z); [openchamber.dev/blog/ai-coding-complaints](https://openchamber.dev/blog/ai-coding-complaints/)

### Inferences
- The recurring theme across independent sources: excellent OpenCode-first experience with best-in-class mobile remote access; the main structural weakness is OpenCode-only harness lock-in — which for the owner (already running everything through OpenCode harness + custom OpenAI-compatible providers) matters less than for T3 Code's multi-harness users, except for the Codex/Antigravity CLI subscriptions the owner dispatches as harnesses.
- T3 Code's advantages per the same community: multi-harness support, maturity/scale (84–92k stars), orchestrator MCP for sub-agents — but "less bugs" cuts toward OpenChamber in direct comparisons.

### Gaps
- Little raw Reddit discussion found directly (mostly aggregated/snapshot); r/LocalLLaMA and r/ChatGPTCoding threads not located in this research pass.
- No T3-Code-users-migrated-to-OpenChamber first-person writeup found.

## Delegation/orchestration for the owner's workflow

### Takeaway
OpenChamber ships native delegation: Leads (coordinating agents over an area), Workflows (agent fans a task out to many background agents; agents can start/message/follow other sessions via the Agent Control Tool), Multi-run (≤5 parallel models, worktree-isolated), Session Goals (audited continuation), and scheduled/cron tasks. What's missing vs the owner's current setup is documented external/scripted control (no public REST dispatch API found) and a stats DB equivalent.

### Cited Findings
- Roadmap "Shipped — Workflows and Session Control": "An agent starts, messages and follows other sessions, and fans a large task out to many agents in a background workflow" — [openchamber.dev/roadmap](https://openchamber.dev/roadmap/)
- Docs: [Leads](https://docs.openchamber.dev/leads/), [Workflows](https://docs.openchamber.dev/workflows/), [Agent Control Tool](https://docs.openchamber.dev/agent-control-tool/), [Sessions in Work](https://docs.openchamber.dev/sessions-in-work/), [Scheduled Tasks](https://docs.openchamber.dev/scheduled-tasks/), [Session Goals](https://docs.openchamber.dev/session-goals/) — [docs sidebar](https://docs.openchamber.dev/providers/)
- Multi-run isolation: each run its own session + optional worktree/branch — [GitHub README](https://github.com/openchamber/openchamber)
- Remote instance management: desktop connects to instances on other machines over SSH; move sessions between machines; use a project on another machine — [docs sidebar](https://docs.openchamber.dev/remote-instances/); [openchamber.dev/llms.txt](https://openchamber.dev/llms.txt)
- External automation surfaces that DO exist: CLI (start/stop/status/tunnel/pairing), env-var configuration (`OPENCODE_HOST`, `OPENCODE_SKIP_START`, `OPENCHAMBER_UI_PASSWORD`), extensions SDK + Host API — [openchamber.dev/llms.txt](https://openchamber.dev/llms.txt); [docs: SDK](https://docs.openchamber.dev/sdk/)
- Planned, not shipped: Isolated Workspaces (container/K8s), Hosted Web Client, Token Budgets, Computer Use, Project Memory, Agents Observability Layer — [openchamber.dev/roadmap](https://openchamber.dev/roadmap/)

### Inferences
- Owner-fit scorecard: Win+Linux dualboot ✅ (native builds both); phone access ✅ (best-in-class per community, QR pairing + relay); headless server ✅ (systemd/Task Scheduler + UI password); per-thread provider/model ✅ (per-session picker, per-agent defaults, auto routing); worktree orchestration ✅ (multi-run, leads, workflows); external scripted dispatch ⚠️ (no documented REST API — biggest open question for the `agent-usage`/dispatch pipeline); run-stats DB ⚠️ (in-app stats page, no export documented).

### Gaps
- Whether the OpenChamber web server exposes a documented HTTP API for session control (beyond what the UI uses internally) — not found; would need source inspection of the repo (`packages/`) to confirm.
- Whether multiple OpenChamber instances (one per machine) sync sessions — docs suggest each instance keeps its own sessions; accounts/sync is in progress.

## Source-quality notes for the report writer

- **Primary/vendor:** openchamber.dev (home, download, roadmap, changelog, blog), docs.openchamber.dev, GitHub repo/README — authoritative for features but self-serving in comparisons (they published "Orca vs Herdr vs T3 Code vs Paseo" and "36 tools compared" posts).
- **Strong independent:** HN thread 49233448 + 49234395, hackerapproved.com aggregation, blog.tomrochette.com (6-month daily user), blog.ruixe.net (daily user, Dec 2026), enjoy.dev comparison (Nov 2026), LinkedIn/Shadowgraph (founder identity).
- **Weak/SEO:** aitoolgarage.com compare page, toolsdepth/aireiter reviews (Aug 2026, v1.x era — features have moved since), gildhq T3 Code review (about T3, useful as contrast).
- **Stale spots:** most third-party reviews are Aug 2026 (v1.18 era, ~8k stars); treat feature claims from them as historical unless confirmed on Dec docs.