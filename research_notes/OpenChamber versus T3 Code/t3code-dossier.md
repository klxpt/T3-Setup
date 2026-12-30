# T3 Code — Capability Dossier (for the OpenChamber switch decision)

Compiled Dec 30, 2026. Research sources: t3.codes official docs/FAQ, GitHub repo (`pingdotgg/t3code`), release notes, GitHub issues, HN, and third-party comparisons (checked Nov–Dec 2026). Owner context: Win11 + CachyOS dualboot, t3 CLI v0.1.14, worktrees under `~/.t3/worktrees`, state in `~/.t3/userdata/statev2.sqlite`, heavy MCP delegate_task/thread orchestration, Strata local model.

---

## 1. What is T3 Code? (architecture)

### Takeaway
T3 Code is not an agent itself — it's an open-source **control plane ("cockpit")** around coding agents. A local server (the "Host"/"Environment") runs on your machine and drives installed harness CLIs; thin clients (desktop, web, iOS/Android) render threads. Theo (t3.gg/pingdotgg) built it; it's MIT-licensed and forkable.

### Cited Findings
- t3.codes homepage/docs: control plane architecture — a **Host/Environment server** runs on your machine and drives harnesses you already have installed; clients (desktop/web/mobile) connect to it. Not a harness itself. ([t3.codes](https://t3.codes/), [t3.codes/docs](https://t3.codes/docs))
- Qutzl analysis (Nov 3, 2026): frames T3 Code as the "cockpit" for coding agents, distinct from the harnesses underneath; mentions tstack skills (sol-loop, full-send, full-stop). ([insights.qutzl.net](https://insights.qutzl.net/articles/t3code-open-source-agent-control-app/))
- GitHub README: MIT license, free/open, "performance is a feature", forkable. ([github.com/pingdotgg/t3code](https://github.com/pingdotgg/t3code))
- State lives in `~/.t3/userdata` (statev2.sqlite); worktrees under `~/.t3/worktrees` — matches owner's install. `t3 doctor` inspects DB size and reclaims disk space. ([docs/user/cli.md](https://github.com/pingdotgg/t3code/blob/main/docs/user/cli.md))

### Inferences
- The cockpit framing means switching to OpenChamber doesn't lose harness subscriptions — it loses the orchestration layer (which is T3's real value: threads, MCP orchestration, remote access, scheduling).
- Owner's SQLite state file and worktree layout are exactly the components implicated in the Windows OOM/cleanup issues (see §9).

### Gaps
- No first-party architecture diagram or doc on the internal server process model (single process? how many subprocesses per thread?) beyond what docs imply.

---

## 2. Supported harnesses

### Takeaway
T3 Code drives **many harnesses, not just OpenCode**: Claude Code, Codex, OpenCode, Grok Build, Antigravity, Kiro, Pi, Muse Code, fx, GitHub Copilot, plus **any ACP agent**. BYO subscriptions or API keys. Local models are not the focus (frontier agents only per FAQ; Ollama only for thread titles).

### Cited Findings
- GitHub README harness list: Claude Code, Codex, OpenCode, Grok Build, Antigravity, Kiro, Pi, Muse Code, fx, GitHub Copilot, "any ACP agent". ([github.com/pingdotgg/t3code](https://github.com/pingdotgg/t3code))
- t3.codes/docs user guide: harness support incl. Kiro/Pi/fx/any ACP; BYO subscription; code stays on your machine; host must stay awake. ([t3.codes/docs](https://t3.codes/docs))
- Mira pricing write-up (Dec 5, 2026): FAQ says "T3 Code focuses on frontier coding agents" — local models not supported (beyond title generation). ([mira.pro](https://mira.pro/writing/t3-code-pricing))
- continuumcode.ai guide (Aug 20, 2026): T3 has no local-model focus; OpenCode Go is $10/mo. ([continuumcode.ai](https://continuumcode.ai/guides/t3-code-vs-opencode/))
- Theo's "T3 Code broke me" video (Oct 29, 2026): multiple instances of the same provider possible with different auth/home dirs. ([youtube.com/watch?v=uLGxb4F3SyI](https://www.youtube.com/watch?v=uLGxb4F3SyI))

### Inferences
- Owner's Strata local model setup is the biggest harness-side differentiator: it lives in OpenCode's provider config, and T3 would drive it via the OpenCode harness (whatever T3's OpenCode integration surfaces), while OpenChamber is OpenCode-native. Needs verification of how Strata models appear inside T3 threads.
- The alpha began Codex-only (Theo's alpha-drop video) and expanded fast — the harness list grew with the project, so older articles undercount.

### Gaps
- No doc found listing exactly which models each harness exposes inside T3 (does T3's OpenCode harness show custom providers like Strata?). Not verified in owner's install.

---

## 3. Orchestration (threads, delegate_task, worktrees, lineage, scheduling, linked environments, PRs)

### Takeaway
This is T3's core strength and the richest automation surface. Threads spawn in **namespaced worktrees by default**; an **orchestrator MCP server** exposes 11 tools (delegate_task, create_threads, t3_thread_send/wait/read/interrupt, task_status/cancel, capabilities) for agents that manage agents. Deeper features: lineage tracking ("subagent" relationship), stacked PRs via baseRef, scratch threads, permission ceilings (children can't out-rank parents), credential scoping, durable workflows (`t3 workflow`), scheduled tasks, and linked environments (`t3 environment link`).

### Cited Findings
- **Delegate MCP**: `delegate_task` schema — task, target, isolation `shared|worktree`, mode `async|wait`, timeoutMs ≤45s, role, runtimeMode; plus `task_status`/`task_cancel`. ([t3code.everdoc.dev/reference/mcp.md](https://t3code.everdoc.dev/stable/reference/mcp.md))
- **Subagents doc**: delegated vs provider-native subagents table; stopping a parent stops children; permission ceiling rules. ([t3.codes/docs/subagents](https://t3.codes/docs/subagents))
- **Orchestrator MCP server** (repo docs/orchestration-v2, shipped in v0.1.0, Oct 15, 2026): 11 tools — `orchestrator_capabilities`, `delegate_task`, `task_status`, `task_cancel`, `create_threads` (1–20), `t3_thread_launch` (workspaceStrategy `root|worktree|existing_worktree`), `t3_thread_list`, `t3_thread_read`, `t3_thread_send`, `t3_thread_wait`, `t3_thread_interrupt`; MCP endpoint `http://127.0.0.1:<port>/mcp`, server key `t3-code`; stacked PRs via `baseRef` + `startFromOrigin:false`; scratch threads; send modes `auto/queue/steer/restart`; credential scoping; lineage relationship `"subagent"`; typed failures. Source of truth: `packages/contracts/src/orchestratorMcp.ts`. ([orchestrator-mcp-server.md](https://github.com/pingdotgg/t3code/blob/main/docs/orchestration-v2/orchestrator-mcp-server.md))
- **v0.1.0 release** (Oct 15, 2026): "Agents that manage agents". ([releases/tag/v0.1.0](https://github.com/pingdotgg/t3code/releases/tag/v0.1.0))
- **HN sentiment** (viraptor, Oct 21, 2026): namespaced worktree spawning by default, steer/queue message behavior, referencing other threads and spawning specific workers, inbox-style thread handling, mini browser integration — switched from cmux, "would 100% recommend". ([news.ycombinator.com/item?id=50175375](https://news.ycombinator.com/item?id=50175375))
- **Permission modes**: Supervised / Auto-accept edits / Auto / Full access. ([t3.codes/docs](https://t3.codes/docs))
- **Scheduled tasks + linked environments**: confirmed in T3 docs and devopspack guide (Nov 26, 2026) covering T3 scheduled tasks and VPN/Tailscale server setups. ([devopspack.com](https://devopspack.com/t3-code-server-setup-vpn-tailscale-scheduled-tasks/))
- **Workflows**: `t3 workflow` — start/steer durable workflows with `resume`, `questions`, `signal`, `hooks`, `store` (docs/user/workflows.md referenced from CLI docs). ([docs/user/cli.md](https://github.com/pingdotgg/t3code/blob/main/docs/user/cli.md))
- **link_pull_request** (owner uses it): one-click PR flow per README; PR previews praised on HN. ([github.com/pingdotgg/t3code](https://github.com/pingdotgg/t3code))

### Inferences
- T3's orchestration is **protocol-deep** (typed failures, lineage, privilege non-escalation, credential scoping), whereas OpenChamber's comparable features (multi-run ≤5 models, Fusion, Session Goals, schedules) are **model-comparison-centric**. Owner's delegate_task/thread workflow has no exact OpenChamber equivalent.
- OpenChamber multi-run = same task on up to 5 models; T3 threads = different tasks/harnesses with lineage. Different axes.

### Gaps
- No dedicated fetched page for scheduled tasks or linked environments docs (only confirmed via CLI docs + devopspack + search snippets); exact scheduled-task schema not captured.
- `link_pull_request` mechanics not verified beyond README mention.

---

## 4. Automation surface (CLI, MCP, headless)

### Takeaway
Strong and scriptable: `t3 serve` runs headless; `t3 thread start/send/show/list` scripts threads with `--wait`/`--json`; `t3 up` sets up remote access + background service; the orchestrator MCP server lets any MCP-capable agent control threads. Workflows add durable, resumable automation with hooks.

### Cited Findings
- **CLI reference** (docs/user/cli.md): `t3 serve` (no browser, `--lan/--tailscale-serve/--host/--port/--base-dir`), `t3 up` (T3 Connect/LAN + background service), `t3 thread` (start, send, show, configure, settle, list; `--wait`, `--json`, `--worktree`, `--provider`, `--model`), `t3 workflow`, `t3 environment link <addr> --pairing-code`, `t3 doctor`, `t3 trace`, `t3 triage`, `t3 policy` (MDM/GPO), `t3 browser` (headless preview browser on Linux). Install: `curl -fsSL https://t3.codes/install.sh | sh` / `irm https://t3.codes/install.ps1 | iex` / `npx t3@latest`. ([docs/user/cli.md](https://github.com/pingdotgg/t3code/blob/main/docs/user/cli.md))
- **Bot Doctor guide** (Dec 4, 2026): `t3 up` on headless Mac/Linux so background threads survive logout and run from cron. ([botdoctor.io](https://botdoctor.io/guides/t3-code-cli-headless/))
- **MCP endpoint**: `http://127.0.0.1:<port>/mcp`, server key `t3-code`; `npx t3 serve` per Theo's video. ([orchestrator-mcp-server.md](https://github.com/pingdotgg/t3code/blob/main/docs/orchestration-v2/orchestrator-mcp-server.md))
- **Remote access**: T3 Connect (relay), LAN, Tailscale, self-host; `t3 pair` one-time pairing URL/QR; `t3 connect --for email` to add machines; device approval flow. ([docs/user/remote-access.md](https://github.com/pingdotgg/t3code/blob/main/docs/user/remote-access.md))

### Inferences
- Owner's headless usage (server + cron-style scheduled tasks) is a first-class documented pattern, not a hack — matches the Bot Doctor guidance for `t3 up` + background service.
- `t3 thread --json` + `--wait` makes T3 scriptable from shell, complementary to (not replacing) the MCP surface.

### Gaps
- Windows headless story: docs show install.ps1 and a service command, but whether `t3 service` runs on Windows as a real service vs tray process isn't confirmed.
- Workflows doc page not fetched in full.

---

## 5. Providers, BYOK, local models

### Takeaway
**BYO everything** — T3 Code sells no model access; you pay your own providers (subscription, API key, or OpenRouter). T3 Connect (relay) is free ≤3 hosts. Local models are explicitly out of scope ("frontier coding agents"); Ollama is used only for thread titles.

### Cited Findings
- FAQ: "How much does T3 Code cost? Nothing. You pay your own model/agent providers. T3 Connect is free for up to 3 connected host machines per account (phones and browsers don't count)." ([t3.codes/docs/faq](https://t3.codes/docs/faq))
- Mira (Dec 5, 2026): model usage not sold by T3 — subscription, API key or OpenRouter; local models not supported per FAQ. ([mira.pro](https://mira.pro/writing/t3-code-pricing))
- T3 Connect tiers: free 3 hosts; link T3 Chat Pro → 10 hosts; Premier → 100 (PRs #25931/#26366 merged Oct 27–28, 2026). Cancel/downgrade keeps linked machines but blocks new adds. ([t3.codes/docs/faq](https://t3.codes/docs/faq), [PR #25931](https://github.com/pingdotgg/t3code/pull/25931))
- T3 usage telemetry opt-out (per enjoy.dev summary of T3 FAQ). ([enjoy.dev](https://enjoy.dev/blog/opencode-gui/))
- continuumcode.ai: T3 free, no paid tier of its own; OpenCode Go $10/mo. ([continuumcode.ai](https://continuumcode.ai/guides/t3-code-vs-opencode/))

### Inferences
- Owner's Strata local model is the only genuinely local piece of this stack; OpenChamber (OpenCode-native) would handle it natively, T3 would need it via OpenCode harness config — a real switching consideration.

### Gaps
- Whether T3's OpenCode harness passes through custom provider configs (Strata) unmodified — untested.
- T3 Chat pricing itself not on T3 Code pages (separate product).

---

## 6. Platforms

### Takeaway
Windows, macOS, Linux (desktop app); web (app.t3.codes); iOS + Android apps. Headless server on any of them. Built-in preview browser (with Linux AppArmor setup via `t3 browser setup`).

### Cited Findings
- GitHub README: desktop/web/mobile; iOS/Android apps; T3 Connect/LAN/Tailscale remote access. ([github.com/pingdotgg/t3code](https://github.com/pingdotgg/t3code))
- t3.codes/docs: desktop app, web (app.t3.codes), mobile apps; host must stay awake; "Keep running in tray" (Labs) on Windows/Linux with system tray. ([t3.codes/docs](https://t3.codes/docs), [remote-access.md](https://github.com/pingdotgg/t3code/blob/main/docs/user/remote-access.md))
- Bot Doctor: headless Mac/Linux supported; Linux needs `t3 browser setup` for the preview browser. ([botdoctor.io](https://botdoctor.io/guides/t3-code-cli-headless/))
- runpane.com (Nov 17, 2026): T3 has phone apps, chat-style app; WSL support newer than competitors' with open bugs. ([runpane.com/alternatives/openchamber](https://runpane.com/alternatives/openchamber))

### Inferences
- Owner's dualboot (Win11 + CachyOS) fits: both platforms supported, but Windows is where T3's bug history concentrates (§9), and CachyOS is the safer headless host.

### Gaps
- Mobile app store availability/version numbers not captured.

---

## 7. Pricing & license

### Takeaway
**MIT license** (name/logos/trademarks excluded). App free; models paid to your own providers; the only paid surface is T3 Chat linking to raise T3 Connect host limits (Pro 10 / Premier 100).

### Cited Findings
- MIT license per README; mira.pro notes trademark carve-out. ([github.com/pingdotgg/t3code](https://github.com/pingdotgg/t3code), [mira.pro](https://mira.pro/writing/t3-code-pricing))
- T3 Connect free 3 hosts; T3 Chat Pro 10 / Premier 100 (PR #25931 merged Oct 28, 2026). ([t3.codes/docs/faq](https://t3.codes/docs/faq), [PR #25931](https://github.com/pingdotgg/t3code/pull/25931))
- aitoolgarage comparison: both T3 Code and OpenChamber MIT/TypeScript; stars 92.2k (T3) vs 13.6k (OpenChamber). ([aitoolgarage.com](https://aitoolgarage.com/compare/openchamber-vs-t3code))

### Inferences
- Cost is effectively zero for owner's 2-machine dualboot (under the free 3-host limit); license is fork-safe either way.

### Gaps
- Repo star count conflict: 92.2k (aitoolgarage) vs "84k+" noted elsewhere vs the summary's earlier 13.6k/92.2k reading — verify live count if it matters.
- T3 Chat plan prices (separate product) not captured.

---

## 8. Maturity, release cadence, community

### Takeaway
Roughly 5–6 months from alpha (mid-2026) to v0.1.x (Oct 15 → Dec 2026), shipping fast (0.1.0 → 0.1.17 in ~2.5 months). Community is large and positive (HN: impressive, care, would recommend; Theo claims ~700k users; aiplease: ~11.5% negative sentiment of 218 mentions in 90 days). Theo actively works GitHub issues.

### Cited Findings
- Version timeline: 0.0.27–0.0.29 (Jul 2026), 0.1.0 (Oct 15, 2026), 0.1.3 (Oct), 0.1.6 (Nov), 0.1.13/0.1.14 (Dec), 0.1.17 (Dec; fixes worktree memory #55533). (releases page + issue cross-refs)
- HN thread (Oct 21, 2026): "genuinely impressive project with a lot of care"; switched from cmux; inbox-style threads, PR previews, mini browser praised. ([news.ycombinator.com](https://news.ycombinator.com/item?id=50175375))
- Theo "T3 Code broke me" (Oct 29, 2026): claims ~700k users; external control via chat/iMessage. ([youtube.com](https://www.youtube.com/watch?v=uLGxb4F3SyI))
- aiplease: 25 critical mentions/90d; 11.5% negative of 218 mentions; Theo replies on issues. ([aiplease.app](https://aiplease.app/tools/t3-code/problems))
- aitoolgarage: 92.2k stars vs OpenChamber 13.6k. ([aitoolgarage.com](https://aitoolgarage.com/compare/openchamber-vs-t3code))
- GitHub mirror/sync: "T3 Code now synced between GitHub and GitCafe" (HN parent thread, Oct 2026) — mirror exists. ([news.ycombinator.com](https://news.ycombinator.com/item?id=50175375))

### Inferences
- Young but fast-moving and well-maintained; the fast cadence is also why Windows bugs appear and get fixed quickly (0.1.13 OOM → 0.1.17 fix). Owner on 0.1.14 is one minor behind the 0.1.17 fixes.

### Gaps
- Full release-notes sweep not done (only v0.1.0 + issue-referenced fixes); exact current latest version unconfirmed (0.1.17 referenced by mira.pro Dec 5; owner has 0.1.14).

---

## 9. Known weak spots (esp. Windows stability)

### Takeaway
The weak spot is **Windows + the desktop app/server lifecycle**: backend OOM crashes with a ballooning statev2.sqlite (owner's exact file), worktree cleanup failures, updater partial-extract bugs, "not connected" regressions, and an Avast false-positive that quarantined the app. Mitigated in 0.1.17 but the pattern (state DB growth + Windows AV/tray friction) is structural for a long-running local server.

### Cited Findings
- **Issue #49821**: Windows 0.1.13 backend OOM crashes — 37 crashes/17 days, 950MB statev2.sqlite, worktree cleanup failure; closed via #55883/#62075; 0.1.17 fixes #55533 (worktree memory). (github.com/pingdotgg/t3code issues)
- **Issue #27486**: Windows updater partial extract.
- **Issues #4543/#4002**: Windows "not connected" since 0.0.28; editor-discovery getConfig timeout.
- **Issue #29516**: 0.1.6 won't open on Windows.
- **Issue #26029**: app self-removing — Avast quarantine IDP.HELU.PSE95 (false positive).
- **aiplease**: 11.5% negative sentiment of 218 mentions/90d; 25 critical. ([aiplease.app](https://aiplease.app/tools/t3-code/problems))
- **runpane** (Nov 17, 2026): T3's WSL support is newer, with open bugs; OpenChamber's own WSL project issue (model picker never loads) also noted. ([runpane.com](https://runpane.com/alternatives/openchamber))
- **t3 doctor**: exists precisely for DB size/space reclamation — corroborates state-DB growth being a known operational issue. ([docs/user/cli.md](https://github.com/pingdotgg/t3code/blob/main/docs/user/cli.md))

### Inferences
- Owner is directly exposed: Win11 desktop app + 950MB-class statev2.sqlite history + Avast-class AV risk. Practical mitigations: upgrade 0.1.14 → 0.1.17+, run `t3 doctor --fix` periodically, whitelist `~/.t3` in AV, prefer headless `t3 serve` + web client on Windows.
- The OOM class of bug is inherent to a single long-lived server accumulating thread state — OpenChamber's architecture (web server, OpenCode sessions) has its own growth risks but less desktop-app surface.

### Gaps
- Whether #49821-class fixes fully landed in 0.1.17 vs later unconfirmed; no fetched list of open Windows issues as of Dec 30.
- Owner's current statev2.sqlite size not measured.

---

## 10. T3 Code vs OpenChamber (switch-decision summary)

### Takeaway
**T3 Code = broader, deeper orchestration platform** (multi-harness, MCP agent-orchestration, threads/lineage/workflows, scheduled tasks, remote access, mature CLI). **OpenChamber = OpenCode-native workspace** with multi-run model comparison (≤5 models), Fusion, Session Goals, Changes Walkthrough, Preview, VS Code ext, private relay, mobile betas. Owner's delegate_task/thread workflow, Strata local model, and worktree-centric setup currently favor T3; OpenChamber wins on OpenCode-native model control and multi-run comparison. Neither is obviously "better" — they overlap on threads/worktrees/GitHub but differ on harness breadth vs OpenCode depth.

### Cited Findings
- OpenChamber features (own blog + enjoy.dev): multi-run up to 5 models, Session Goals, Fusion, Changes Walkthrough, Preview, GitHub context, Private Relay, schedules/cron, 160+ integrations, VS Code ext, v2.8.1 (Nov 26, 2026), iOS TestFlight/Android APK betas, Node 24.14+; needs OpenCode 1.14.19+/2.0.18+; OpenCode 1.x limited. ([openchamber.dev/blog/ai-coding-agents](https://openchamber.dev/blog/ai-coding-agents/), [enjoy.dev](https://enjoy.dev/blog/opencode-gui/))
- OpenChamber limits (runpane, Nov 17, 2026): **OpenCode only** — no Claude Code/Codex CLIs; maintainer closed ACP-support request as "not planned for now"; WSL projects can break (model picker). ([runpane.com](https://runpane.com/alternatives/openchamber))
- runpane on T3 (Nov 17, 2026): "chat view like OpenChamber's, for more than one agent"; free MIT app from Theo; runs Claude Code, Codex, etc. ([runpane.com](https://runpane.com/alternatives/openchamber))
- aitoolgarage: stars 92.2k vs 13.6k; both MIT/TS. ([aitoolgarage.com](https://aitoolgarage.com/compare/openchamber-vs-t3code))
- continuumcode.ai (layer ownership): T3 = control plane above harnesses; OpenCode = the agent runtime; OpenCode Go $10/mo; OpenCode phone apps Nov 28, 2026. ([continuumcode.ai](https://continuumcode.ai/guides/t3-code-vs-opencode/))
- devopspack (Nov 26, 2026): T3 scheduled tasks; OpenChamber loops. ([devopspack.com](https://devopspack.com/t3-code-server-setup-vpn-tailscale-scheduled-tasks/))
- T3 orchestration depth: §3 above (11 MCP tools, lineage, privilege ceilings, workflows).

### Inferences
- **Stay on T3 if**: the MCP orchestration workflow (delegate_task, thread_send/wait, lineage, scheduled tasks, linked environments) is the daily driver; multi-harness matters; Windows OOM is fixed by 0.1.17+.
- **Switch to OpenChamber if**: OpenCode + Strata local model is the core and Claude Code/Codex harness breadth is unused; multi-run model comparison or Fusion is wanted; VS Code ext matters; Windows app instability keeps biting.
- **Hybrid worth testing**: T3 can drive OpenCode as a harness, and OpenChamber is OpenCode-only — the Strata model is the one asset that only flows cleanly through the OpenCode side. A cheap experiment: point T3's OpenCode harness at the Strata-configured provider and see if it works; if yes, T3 covers both.
- Owner's stated usage (delegate_task, thread MCP, worktrees, scheduled tasks, link_pull_request, linked environments, 3 MCP servers) is almost entirely T3-native surface — switching means giving up the most-used features, not just a UI.

### Gaps
- No head-to-head benchmark (both are app-level, hard to benchmark).
- OpenChamber's agent-orchestration story (does it expose MCP orchestration like T3's 11 tools?) not deeply verified — only schedules/loops mentioned.
- Star counts, latest versions, and WSL bug status should be re-verified live at decision time.

---

## Source list

| Source | URL |
|---|---|
| T3 Code site/docs | https://t3.codes/ , https://t3.codes/docs , https://t3.codes/docs/faq , https://t3.codes/docs/subagents |
| GitHub repo | https://github.com/pingdotgg/t3code |
| CLI reference | https://github.com/pingdotgg/t3code/blob/main/docs/user/cli.md |
| Remote access | https://github.com/pingdotgg/t3code/blob/main/docs/user/remote-access.md |
| Orchestrator MCP | https://github.com/pingdotgg/t3code/blob/main/docs/orchestration-v2/orchestrator-mcp-server.md |
| MCP reference (mirror) | https://t3code.everdoc.dev/stable/reference/mcp.md |
| v0.1.0 release | https://github.com/pingdotgg/t3code/releases/tag/v0.1.0 |
| T3 Connect tiers PR | https://github.com/pingdotgg/t3code/pull/25931 |
| HN thread | https://news.ycombinator.com/item?id=50175375 |
| Theo videos | https://www.youtube.com/watch?v=hDn8-fK3XaU , https://www.youtube.com/watch?v=uLGxb4F3SyI |
| Qutzl analysis | https://insights.qutzl.net/articles/t3code-open-source-agent-control-app/ |
| Bot Doctor headless guide | https://botdoctor.io/guides/t3-code-cli-headless/ |
| Mira pricing write-up | https://mira.pro/writing/t3-code-pricing |
| aiplease sentiment | https://aiplease.app/tools/t3-code/problems |
| OpenChamber | https://openchamber.dev/blog/ai-coding-agents/ , https://github.com/OpenChamber/openchamber |
| enjoy.dev comparison | https://enjoy.dev/blog/opencode-gui/ |
| continuumcode guide | https://continuumcode.ai/guides/t3-code-vs-opencode/ |
| runpane alternatives | https://runpane.com/alternatives/openchamber |
| aitoolgarage | https://aitoolgarage.com/compare/openchamber-vs-t3code |
| devopspack | https://devopspack.com/t3-code-server-setup-vpn-tailscale-scheduled-tasks/ |

### Open issues referenced (GitHub)
#49821 (Win OOM, 950MB DB), #55883, #62075, #55533 (worktree memory, fixed 0.1.17), #27486 (updater), #4543/#4002 ("not connected"), #29516 (won't open), #26029 (Avast quarantine).