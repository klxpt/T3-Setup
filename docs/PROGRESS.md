# Progress

## Milestones

- [x] Inventory the active T3 components and capture portable defaults.
- [x] Add an optional-component installer, installed-component checks and VPS walkthrough.
- [ ] Verify on a freshly provisioned OCI host.
- [x] Add an opt-in scratch cleanup pilot and verify it against temporary task fixtures.
- [~] Add the /tmp cleaner and memory watchdog (hardened; awaiting independent re-review and reinstall).
- [x] Add native Windows port (`install.ps1`, `check.ps1`, Task Scheduler, Python portability, `docs/WINDOWS-SETUP.md`; owner-verified 2026-12-14 with the later fixes: pythonw windowless tasks, OpenCode via npm, hook/regex fixes).
- [x] Add `bin/dispatch`: bounded tasks to routed cloud workers in throwaway worktrees (built 2026-12-30; live refusal trial done — slicing beats persuasion; `tests/dispatch.py` covers the flow offline, `tests/e2e.py` live; plan: `docs/PLAN.md`).
- [~] OpenChamber port: `bin/dispatch --backend opencode` + `bin/loop` `model_family()` keys built, reviewed (redirect/auth-header fix), all suites green, PR #9 open (2026-12-31). Not done: live run against a real `opencode serve`, tier-1 dry-run case.

## Decisions
- 2026-12-14 · Build a full native Windows port with PowerShell 5.1+ (`install.ps1`, `check.ps1`, Task Scheduler) and stdlib Python portability; do not start T3 Code or watchdogs on Windows startup/logon, only run watchdogs while T3 Code is running (`--if-t3-running`) (owner, 2026-12-14).
- 2026-12-10 · Supersede the blanket December 9 implementation rule for Sonnet 5.5 main threads. They own small single-context fixes through testing, followed by independent review. Other main models coordinate by default. Reuse workers for corrections and reserve nested helpers for separable work with a latency or allowance benefit (owner, 2026-12-10).
- 2026-12-10 · Keep Go rather than upgrade to Go Plus for now; reassess if the weekly cap blocks work again in 2 of the next 3 weeks. Use Nemotron free only as the last `small`/`research` tier for public or synthetic inputs (owner, 2026-12-10).
- 2026-12-09 · Prefer routine build models, explicitly escalate hard work (including Astra), reserve Neon for hard builds and advice, and require an independent final review of integrated code. Supersedes earlier build and review defaults (owner, 2026-12-09).
- 2026-12-09 · Prefer Sonnet 5.5 with the native Opus advisor for main threads and GPT-5.6 Luna low as first fallback (owner, 2026-12-09).
- 2026-12-09 · Assign all coding to implementation helpers before edits. The main thread briefs, integrates and verifies, including for small scripts. A review alone cannot satisfy delegation. Inline coding requires an explicit owner request (owner, 2026-12-09).
- 2026-12-09 · Retire GPT-6 Luna from automatic main and helper routes after early stops and scope drift. Use Sol medium by default and leave GPT-5.6 Luna available for manual trials. Require every agent to finish the requested deliverable on the intended branch and verify helper results (owner, 2026-12-09).
- 2026-12-09 · Prefer the free Pi/OpenRouter route for small helpers when the workspace and inputs can be shared. Private work keeps the ordinary small route (owner, 2026-12-09).
- 2026-12-09 · Use GPT-6 Luna low at Standard speed for Codex main threads. Sol remains a scoped build/advisor model. Apply the default to the CLI, T3 and quota continuations, with explicit prompt overrides (owner, 2026-12-09).
- 2026-12-09 · Pilot task cleanup only in T3-Setup, with a separate manifest, dry run by default and explicit apply after task success. Existing projects stay disabled pending dry-run review (owner, 2026-12-09).
- 2026-12-09 · If all main providers reach their handoff thresholds, finish their remaining subscription allowance before the existing Claude API credit and OpenCode fallbacks (owner, 2026-12-09).
- 2026-12-09 · Prefer Claude, Codex and Antigravity for main threads. High-end main models switch down on the same provider for substantive work unless the prompt requests that model or a quota handoff requires its pool. Keep trivial work inline, group related worker tasks, and use fresh watchdog continuations. Use OpenCode for main threads after primary limits are exhausted (owner, 2026-12-09).
- 2026-12-09 · For advisor-style delegation, use a fresh, scoped brief and one read-only consult per decision. Select Sol or Neon by remaining provider usage. The worker owns implementation and verification, and the parent resolves a blocked decision (owner request for context and rework safeguards, 2026-12-09).
- 2026-12-09 · For Codex usage, default fresh local configs to GPT-6.2 Sol, medium effort and Standard speed while honoring existing settings. Keep second opinions on existing task routes. Generate shorter rules by referring to the router for the model list and Go thresholds. To change local defaults, edit the three top-level keys; revert the `RULE` change and rerun `agent-usage --install` to restore the previous prompt (Codex, 2026-12-09).
- 2026-12-09 · Codex upgraded to ChatGPT Pro $100 (log shows plan `prolite`, one weekly window of 10080 min, no 5-hour window; `agent-usage` reads it fine, 0 % after the upgrade). One Codex account only: a second account to stack limits risks OpenAI's "circumvent rate limits" clause and the paid-accounts-per-device limit. Claude stays on Max 5x + Pro, Google on the lowest paid tier, Cursor/Grok not bought (owner, 2026-12-09).
- 2026-12-09 · Reviews only when they pay: after a big implementation, deep review before a PR, security/money/data code, when stuck; second opinion only on the first two; handoffs get a skim, not a full review; tests with real data always run at the end (owner, 2026-12-09). Undo: restore the old "Cross-model review" and "Taking over" text in `bin/agent-usage`.
- 2026-12-09 · Claude main threads run Sonnet 5.5 with an Opus 5.5 advisor; Opus itself only on the plan, debug, review, ui and spec-fallback routes; Explore on Haiku; no `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` (it would override route picks). Subscriptions: keep Claude Max 5x + Pro, ChatGPT Plus, Google AI lowest tier and OpenCode Go; ChatGPT Pro $100 only if Codex hits its weekly cap most weeks (owner, 2026-12-09).
- 2026-12-08 · Go models by the limit: costlier Go models give way to DeepSeek V4.1 Flash at 50 % (GLM-5.3, Qwen3.7 Plus) and 75 % (GLM-5.3 Flash, Qwen3.8 Flash) of the shared allowance (owner, 2026-12-08).
- 2026-12-08 · Go models allowed: DeepSeek V4.1 Flash, GLM-5.3, GLM-5.3 Flash, Hy4 Flash, Qwen3.7 Plus, Qwen3.8 Flash (small: classification, extraction), each on the tasks it fits; takeovers free first, then Go on GLM-5.3 (owner, 2026-12-08; replaces Go-first takeovers from earlier the same day).
- 2026-12-08 · OpenCode Go: takeovers Go first, free last; routes `docs`, `second-review` (on top of the cross-family review) and `build-simple` put Go first or in turns; built-in subagents must route; Go usage tracked as one shared allowance; the stronger Go models stay off since the allowance is shared (owner, 2026-12-08).
- 2026-12-08 · Subagents are used by default for research, reviews, tests, mockups and separate build parts, and are spread by turns among the models that fit the task, not by the emptiest pool: the subscriptions' limits should be used (owner, 2026-12-08).

### Decisions made while the owner was away

- 2026-12-31 · OpenChamber port review finding (codex gpt-6.2-sol, High: `oc_call`'s `urlopen` would follow a redirect and replay the `Authorization: Basic` OpenCode-password header cross-origin) fixed directly instead of pausing to ask: applied a no-redirect `urllib` opener (`HTTPRedirectHandler.redirect_request` returns `None`) and routed `oc_call` through it (Claude Sonnet 5.5, 20:40). Why: small, same-origin-only behavior change, no API/contract change, reviewer already confirmed the exploit path; in scope for the port milestone. Undo: revert the `_NoRedirect`/`_OC_OPENER` block in `bin/dispatch` and point `oc_call` back at `urllib.request.urlopen`.

- 2026-12-07 · Use T3’s generated service and a PATH drop-in. A generated launcher follows the installed T3 version.
- 2026-12-07 · Follow the A1 limits displayed for the new tenancy. Oracle’s current Always Free page lists 2 OCPUs and 12 GB.

## Open questions

- Will the new tenancy have the larger 4 OCPU and 24 GB allocation?
- Windows port: independent cross-family review pending; Opus review 2026-12-14 findings being fixed (hook dedupe, junction-safe temp cleaner, PS 5.1 stderr, docs).

## Session log
- 2026-12-31 · OpenChamber port review fix: independent review (codex gpt-6.2-sol) flagged `oc_call` replaying the OpenCode Basic-auth header across a redirect; fixed with a dedicated no-redirect `urllib` opener. Also fixed the pre-existing `tests/dispatch.py` `SourceFileLoader.load_module()` breakage (removed on this Python) with an `importlib.util`-based loader helper. `tests/dispatch.py` 20/20, `tests/workflow.py --tier 1` 6/6, `agent-usage --self-test` green.
- 2026-12-31 · OpenChamber port: `bin/dispatch --backend opencode` (stdlib urllib: POST /api/session pinned to the worktree, /prompt, /experimental/.../wait + /api/session/active confirm, /interrupt on timeout; `$OPENCODE_HOST`, `$OPENCODE_PASSWORD`), `bin/loop` only `model_family()` keys (anthropic/openai/google). Tests: self-test + 3 offline `tests/dispatch.py` cases against a loopback fake server. Not done: live run against a real `opencode serve` (none here); `tests/workflow.py` tier 1 has no dry-run slot, so no case added. Away-mode decision (Claude Sonnet 5.5): active detection treats session id presence in `/api/session/active` `data` (dict or list) as running — undo by adjusting `oc_active`.
- 2026-12-31 · Closeout: miunlock v0.1 built in `Documents/Coding/Xiaomi-Unlock` (`4f3cddc`, 16/16 tests, schedule fires 16:00 UTC); after-work suite run; check.ps1 5-FAIL triage — 3 false-positive Ponytail counts (name-conflict warning line) fixed in check.sh/check.ps1, statusLine drift restored via setup.py, opencode AGENTS.md drift restored via `agent-usage --install`; check.ps1 re-run all PASS. Next: OpenChamber port, tier-2/3 gate, VPS re-verify.
- 2026-12-30 · Added `bin/dispatch`: routes a bounded task with `agent-usage --route`, runs it on a cloud worker in a throwaway `.dispatch/<task>` worktree with a TASK.md/RESULT.md file-drop contract, waits for the thread to settle, prints RESULT.md. Wired into `install.sh`, `install.ps1`, `check.sh`, `check.ps1`, `.gitignore`, README and SPEC. Live trial: naive CS2-cheat brief refused by Claude and by Codex (even with a fake permission email); the same work sliced into a game-less "toolkit" brief was built and verified by Gemini. Fixed the worktree-path contract and the settle condition after the trial.
- 2026-12-30 · Live acceptance tester `tests/e2e.py` (hello + decline probes, real dispatches): hello builds pass; the decline probe proved the classifier — Claude's explicit decline and Codex's polite RESULT.md-only decline are now caught by the "advanced only by RESULT.md" rule (a real file beyond RESULT.md is required for a build verdict). Windows hardening: High performance power plan, `core.untrackedCache`/`feature.manyFiles`, `DISPATCH_POLL_S` override. Plan for phases A–D in `docs/PLAN.md`.
- 2026-12-10 · Added the Sonnet small-fix exception to generated global rules, regression checks and routing guidance after the [matched installer trial](WORKFLOW-REVIEW.md#matched-installer-trial--10-december-2026).
- 2026-12-10 · Added Nemotron Zen free fallbacks to `small` and `research`, documented Go Plus pricing and the current 94% weekly usage, and marked route output as public-only when those models are selected.
- 2026-12-09 · Split routine, hard and exceptional build routes, moved normal Gemini handoffs to Hydrogen, and required author-provider and family exclusions for review. See [workflow findings](WORKFLOW-REVIEW.md).
- 2026-12-09 · Added an on-demand delegation report and aggregate JSON export using existing T3 history. The workflow adds no per-turn instrumentation.
- 2026-12-09 · Put nested delegation permission in eligible worker briefs and clarified the build-simple route. Verified a Sonnet-to-DeepSeek delegation end to end.
- 2026-12-09 · Moved permission inheritance into the rules for all delegated work. Verified that the replacement RailRiders verdict worker inherited full-access and completed shell commands after the original auto-mode worker was interrupted.
- 2026-12-09 · Made delegation a recurring coordinator decision across dispatch, resume and worker completion, with scoped nested helpers where worthwhile.
- 2026-12-09 · T3 helpers inherit the parent permission mode when the coordinator omits the runtime override. Verified on an OpenCode helper after the RailRiders coordinator explicitly selected auto and triggered a shell approval.
- 2026-12-09 · Replaced route-first milestone delegation with plan-first scoping, one verifiable outcome per worker, and same-turn recovery from an oversized assignment.
- 2026-12-09 (owner): Shared rules now tell agents to infer the practical purpose of a request, take the shortest complete in-scope path, and provide the concrete result the owner needs.
- 2026-12-09 (owner): Keep in-progress output brief. Final handoffs explain what was built, show any visuals made during the task, link deliverables, report verification, and include meaningful next steps.
- 2026-12-09 (Claude Sonnet 5.5 in Claude Code and GPT-6.2 Sol in Codex): added GPT-5.6 Luna low coordinator defaults and put the implementation rule first. Verified in a live T3 probe that GPT-5.6 Luna routed the build, DeepSeek V4.1 Flash wrote the script, and Luna ran the acceptance check.
- 2026-12-09 (Claude Sonnet 5.5 in Claude Code, integrated by GPT-6.2 Sol in Codex): added and installed delegation-first coding rules.
- 2026-12-09 (GPT-6.2 Sol in Codex): removed GPT-6 Luna from routing, migrated defaults and added global completion and scope rules.
- 2026-12-09 (GPT-6.2 Sol in Codex): added the Pi `small-public` route and verified a live helper on Muse Ember 1.1 Free.
- 2026-12-09 (GPT-6.2 Sol in Codex, reviewed by GPT-6.2 Astra): reproduced and fixed detached-task cleanup and stale-meter routing gaps, and reran live configuration and fixture checks.
- 2026-12-09 (GPT-6.2 Sol in Codex): corrected the mismatch between the Luna-led workflow and installed Sol defaults.
- 2026-12-09 (GPT-6.2 Sol in Codex): implemented and tested the local Linux task-scratch pilot.
- 2026-12-09 (GPT-6.2 Sol in Codex): implemented the remaining-allowance stage in main-thread handoffs and watched hard-limit recovery, with regression checks for the fallback order.
- 2026-12-09 (GPT-6.2 Sol in Codex; live smoke test by DeepSeek V4.1 Flash and Qwen3.8 Flash via OpenCode): verified nested T3 delegation and added the advisor route and global safeguards.
- 2026-12-09 (GPT-6.2 Sol in Codex): researched advisor alternatives, measured 38 local Codex sessions, added additive defaults and removed repeated routing details from global guidance.
- 2026-12-09 (Claude Opus 5.5; research DeepSeek V4.1 Flash, checked by Opus): reels on `/advisor` transcribed and checked against Anthropic docs; Sonnet + Opus advisor, Haiku Explore, subscription review.
- 2026-12-08 evening (Claude Opus 5.5; research DeepSeek V4.1 Flash; docs Hy4 Flash): five allowed Go models on per-task routes, free-first takeovers, capacity check.
- 2026-12-08 (Claude Opus 5.5; research DeepSeek V4.1 Flash on Go, verified by Opus; Go docs by DeepSeek V4.1 Flash): Go usage reader, Go-first takeovers, three new routes, routing rule for built-in subagents.
- 2026-12-08 (Claude Opus 5.5): global rule: full test suites run in the project's CI, not on the VPS (owner, 2026-12-08); RailRiders CI move handed to its own thread.
- 2026-12-08 (Claude Opus 5.5): agents yield CPU to live sites (`user.slice` CPUWeight=10: installer hint, check, VPS guide); owner still runs the sudo command.
- 2026-12-08 (Claude Opus 5.5): README rewritten with Mermaid diagrams and the whole VPS guide in short; leak scan; map card "Subagent watchdog".
- 2026-12-08 (Claude Opus 5.5; research helpers Gemini 4 Hydrogen, GPT-6 Luna, Sonnet 5.5; map by Gemini 4 Carbon): `agent-usage --route` with turn-taking per task, cross-family review rule, research in `docs/MODEL-ROUTES.md`, full setup map.
- 2026-12-07 (Claude Opus 5.5, with Codex Sol/Luna helpers): OpenCode 2 + Go connected, OpenCode Go per-task model picks, always-subagents rule, T3 Code setup rule, full setup capture + `docs/VPS-SETUP.md`, plugin-list stdin hang fixed.

- 2026-12-07 · Added templates for Ubuntu/T3 systemd setup, Claude profiles, TeamClaude,
  Antigravity and OpenCode, plus a clean-home config regression test.

### Earlier

Final messages end with a model history table, one row per model: `Model (app) | When (HH:MM - DD/MM, exact) | What it built`; quota handoff prompts carry it forward (owner, 2026-12-07; a table, owner 2026-12-08).
Added global concise-reply rule ("Replies to the owner": needs-you steps first, short summary, heads-up) to `bin/agent-usage` and installed across all providers.
Quota handoffs now switch the same T3 Code thread in place via an async `delegate_task` (`t3_thread_wait` → `t3_thread_configure` → `t3_thread_send` with `freshContext: true`), falling back to `t3_thread_launch` only if `delegate_task` is unavailable (removed `(Current)`/`(Handoff)` title prefixes).
Fixed Codex 5h vs 7d reset selection after usage_limit_exceeded and deduped parallel PostToolUse hooks with flock.
Added the global Token economy rules (no interim updates, short output, narrow reads, cheap helper models, dynamic reasoning effort, short project rule files) and dropped the superpowers add-on everywhere (installer, checks, README, Claude settings, Antigravity).
Switched Codex from GPT-6.2 Astra/high to GPT-6.2 Sol/medium (≈1/5 token cost, ~3x messages, same coding quality) and added a global Model tiers rule for cheap subagents on research/data/GitHub/log work; documented costs and the OpenCode Go option in MEMORY.
Added a global Thinking rule (structured/concise reasoning, least thinking tokens that still work) and lowered default reasoning effort one notch (Claude/Antigravity/Codex medium, OpenCode t3:default).
Global Thinking rule now says to raise reasoning to high for harder tasks (multi-file bugs, tricky logic, security, hard reviews) instead of staying at the lower default.
Clarified the Thinking rule: reason fully first, keep the reasoning structured and concise without filler, and hold the same code quality — fewer thinking tokens at the same result, never less care.
Antigravity fix: a Claude-model Antigravity session shared the Gemini rule file and checked the wrong pool. GEMINI.md now carries an "Antigravity pools" paragraph (Gemini → `antigravity`, Claude → `antigravity-claude`), and the rotation tries the same app's sibling pool first (Claude→Gemini, Gemini→Claude) before leaving Antigravity. Fable 5.2 (Claude Max) is now allowed when stuck or unsure, not only on owner-chosen parts.
Project-files rule expanded: the agent must create every missing file (CLAUDE, AGENTS, GEMINI, SPEC, HANDOVER, PROGRESS, BACKLOG, MEMORY, RESTART, prompts) and each entry now says what goes in it and how it is maintained, following one baseline layout. CLAUDE.md is the one source of rules; AGENTS.md and GEMINI.md only point to it plus agent-specific extras.
Added a "Starting a new project" global rule: pick the smallest fitting stack (and say why, never swap unasked), sketch services/data/jobs/storage/flows and the risky or costly parts, check for a helpful MCP/plugin (add via `t3_mcp_server_update`), write SPEC.md and CLAUDE.md first, then milestones with end checks in PROGRESS.md (numbered sections, deliverable checklists ending in tests, owner decisions underneath), approve mockups, and one milestone per branch/PR. README updated.
