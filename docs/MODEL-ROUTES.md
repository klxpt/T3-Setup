# Model routes

Which model does which kind of work, and why. `agent-usage --route <task>` reads the same table
(`ROUTES` in `bin/agent-usage`). Research 2026-12-08 by three helpers, one per app (Gemini 4
Hydrogen, GPT-6 Luna, Claude Sonnet 5.5); figures marked "unconfirmed" came from one third-party
source.

## How a model is picked
- Each task lists tiers of models that fit it about equally well, best tier first.
- Inside the first tier with a free provider, calls **take turns** (a counter per task in
  `~/.cache/agent-usage/routes.json`). Every subscription's limits then get used, instead of one
  app doing everything while the others go unused (owner, 2026-12-08).
- A provider at its hand-off threshold is skipped. The caller's own app gets a turn only when
  nothing else in the tier is free, because its main thread already uses that pool.
- A provider with a recent watchdog-recorded hard limit is skipped until the cooldown expires,
  even if its usage meter reports room.
- Reviews require both author lists, e.g. `--route review --skip claude,codex --not claude,gpt`. Use `other` for model families outside Claude, GPT and Gemini. The router excludes sibling billing pools on the same driver. An empty eligible set leaves review pending. On a worker retry `--skip` can exclude the provider that just failed.
- The limit watchdog sees only main threads: the parent agent continues a subagent that stopped
  in the same child thread to keep its worktree. Reuse context for a same-model retry. For a model
  change, configure the child, then send a fresh-context continuation with the remaining task,
  findings, changed files and next check. On a usage limit, skip its provider; for other errors,
  retry once on the same model before trying the next pick.
- Built-in subagents route too (Claude's Explore and general-purpose `Agent`, Codex's own): when
  the route names another provider, use `delegate_task` instead. OpenCode Go's models share one
  allowance, and `agent-usage` tracks it as one, so a Go pick spends the same pool.

## Tasks

| Task | Tier 1 (in turns) | Then | Why |
|---|---|---|---|
| plan | GPT-6.2 Sol high | Opus 5.5 high · Gemini 4 Carbon high | Use for a separate, consequential planning decision |
| build | Sonnet 5.5 medium · GPT-5.6 Luna medium · Gemini 4 Hydrogen medium | — | Normal implementation with a testable outcome |
| build-hard | Opus 5.5 high · GPT-6.2 Sol high · Gemini 4 Neon high | — | Difficult multi-file logic, consequential failure modes or a demonstrated blocker |
| build-hardest | GPT-6.2 Astra high | — | Explicit choice for exceptional cross-service risk or a hard blocker |
| advisor | GPT-6.2 Sol medium | Opus 5.5 medium | One bounded decision. On Claude use native Opus once |
| advisor-hard | Gemini 4 Neon high · GPT-6.2 Sol high | Opus 5.5 high | One difficult decision that merits stronger reasoning |
| debug | GPT-6.2 Astra high · Opus 5.5 high · Gemini 4 Carbon high | - | The deepest reasoner of each family |
| review | GPT-6.2 Sol high | Opus 5.5 high · Gemini 4 Carbon high | Exclude every author provider and model family |
| review-hard | GPT-6.3 Astra high | Opus 5.5 high | Security and money-sensitive reviews. No Carbon fallback: 47% of its Dec reviews were bad (workflow audit) |
| ui | Opus 5.5 high · Gemini 4 Carbon high | GPT-6.2 Astra | WebDev Arena: Claude leads (Fable 1838, Opus tops design-to-site), Carbon 1768, Astra-class 1764 |
| spec | Fable 5.2 high · Gemini 4 Carbon high · GPT-6.2 Astra high | Opus 5.5 | The strongest reasoner of each family; no direct spec benchmark found |
| tests | DeepSeek V4.1 Flash (OpenCode Go) | Gemini 4 Hydrogen · Sonnet 5.5 · GPT-5.6 Luna low | Cheap and fast: Bug Hunt 42.7 fixes (GLM-5.3 19.0), AA long-context 82.7-84.0 %, 206 tok/s, but very verbose. Sonnet: Terminal-Bench 4.0 70.6 %; Hydrogen: 57 % with a low quota cost |
| research | DeepSeek V4.1 Flash · Qwen3.7 Plus (OpenCode Go) | Gemini 4 Hydrogen · GPT-5.6 Luna low, then Haiku 5.5, then Nemotron free | DeepSeek is strong on long context (AA 82.7-84.0 %); Qwen3.7 Plus leads MRCR-v2 91.7 % and AA-LCR 73.0 %, but is weak at terminal work (Terminal-Bench 4.1 1.0 %). Hydrogen is fast and multimodal; Luna is the cheapest OpenAI model |
| visual | Gemini 4 Hydrogen · GPT-6.1 Terra | Sonnet 5.5 | Native multimodal. Terra is OpenAI's visual and computer-use model |
| small | DeepSeek V4.1 Flash · Qwen3.8 Flash (OpenCode Go, in turns) | Haiku 5.5 low · GPT-5.6 Luna low · Gemini 4 Hydrogen low, then Nemotron free | Cheap and fast (206 tok/s), though very verbose, so it gets small, precise fixes; Haiku is weak at agentic work (Terminal-Bench 39 %) |
| small-public | Pi · OpenRouter Muse Ember 1.1 free, low thinking | Normal `small` route, including Nemotron free as its last tier | Low-cost helper for public or synthetic inputs in a shareable workspace |
| docs | Hy4 Flash (OpenCode Go) | Gemini 4 Hydrogen · GPT-5.6 Luna low, then Haiku 5.5 | Concise (73.9M tokens on AA's run) and cheapest ($0.056/task), but weak at terminal work (Terminal-Bench 4.1 11.8 %) and low AA non-hallucination rate (7.6 %), so the main agent checks its docs |
| second-review | DeepSeek V4.1 Flash · GLM-5.3 Flash (OpenCode Go, in turns) | Sonnet 5.5 · GPT-5.6 Luna low · Gemini 4 Hydrogen | Cheap extra opinions: DeepSeek finds many bugs (Bug Hunt 42.7 fixes); GLM-5.3 Flash is good all-round (SWE-bench 92.0 %, Vals) but slow to first token (64.8 s). A fourth-family opinion on top of the main review |
| build-simple | GLM-5.3 (OpenCode Go) · GPT-5.6 Luna medium · Gemini 4 Hydrogen medium | Sonnet 5.5 medium | Bounded changes with a known interface and check |

**Nemotron free fallbacks (owner, 2026-12-10).** `opencode/nemotron-3.5-lightning-free` and `opencode/nemotron-3.5-super-vl-free` are the last tier of `small` and `research` only, after every paid or provider candidate, in turns, on the free OpenCode provider (`opencode-free`; unknown usage counts as free). They are for public or synthetic inputs only: free models have daily caps and weaker privacy, so never give them private code or data. No other route uses them.

The `small-public` route checks Pi's T3 readiness, authentication and free model listing.
Pi is a helper only. The router has no free-quota meter for OpenRouter. On a Pi error or
rate limit, reroute the remaining small task without Pi (`--route small` or `--skip pi`).

## Implementation ownership

- Check the plan and checkout first. A Sonnet 5.5 main thread implements and tests a small fix directly when it has one outcome and shares context with its test. On Claude Code it then runs `agent-usage --route review --skip claude --not claude`. Use the actual author provider and family on other runtimes.
- GPT-5.6 Luna and other main models coordinate unless explicitly asked to code inline. Every coordinator delegates independent milestone outcomes in parallel. Each worker receives the relevant paths, file ownership and an acceptance check.
- After dispatch, on resume and as results arrive, look for newly ready work without an owner. Assign it while other workers run. When only active workers remain, let the runtime wake the coordinator.
- After a scope correction, inspect partial changes, preserve useful work, and dispatch the corrected assignments in the same turn. Keep approvals attached to the operations that require them.
- For work assigned to a helper, use `build-simple` for straightforward implementation with a known interface and check. Use `build` for complex implementation and `ui` for visual work. Classify data wiring, fixtures and validation by their own scope even when they support a page.
- A T3 worker needs permission to delegate in its immediate brief. Give eligible workers that permission, route the subtask from the worker’s provider, and pass just the paths and acceptance check it needs. Keep advisor calls and explicit solo assignments single-agent. Use Haiku or another cheap worker for independent work off the critical path or when saving stronger-model allowance justifies the delay. The original author fixes review findings and reruns the check. For a Sonnet-owned fix this is the main thread. Review the revised code with every author excluded.

## Bounded advisor calls

The preferred main thread is Claude Code Sonnet 5.5 medium with its built-in Opus advisor.
Codex GPT-5.6 Luna low is the first fallback. A native consultation covers that decision.

- Use GPT-5.6 Luna low at Standard speed to coordinate Codex main threads. Automatic routes exclude GPT-6 Luna. Use the small, research and tests routes for narrow tasks across providers. Ordinary Codex builds use Luna medium. Sol high and Astra high require the harder build routes. A prompt can explicitly keep Sol or Astra in charge.
- The worker closest to a decision can ask an advisor directly, including from a delegated thread if its runtime permits. Use `agent-usage --route advisor --me <provider>`. Sol medium is first choice and Opus medium is its fallback. For hard decisions, use `advisor-hard`. A worker already consulting Claude's own advisor counts that consultation for the same decision. Formal reviews still follow the project's review rules.
- Use a fresh brief (`delegate_task` with only the task text). Include one decision, the viable options, the smallest useful evidence, and file references at the relevant commit or worktree. Give each deliverable one owner. A helper can read an essential excerpt on demand, then return a recommendation, reason, and confirming check or missing evidence in a few bullets. Shared instructions and the helper's own reads still consume context.
- Allow one advice call per decision across the thread tree, with no delegation by the advisor. If the route is unavailable, the child cannot delegate, or the evidence is insufficient, send the blocker to the parent for a decision. The worker applies the decision and verifies it against the acceptance check. These brief, call and response limits are agent instructions. Codex's native V1 depth setting does not cap V2 or T3 delegation. [Codex configuration source](https://github.com/openai/codex/blob/main/codex-rs/config/src/config_toml.rs)
- Group work that shares evidence. Skip a model switch or separate agent for a trivial one-turn task. For substantive work, each cost-driven switch gets one attempt and one short continuation. Quota handoffs also start fresh; a watchdog continuation fetches the last unfinished request and the relevant handover notes, then reads older messages only when needed.
- A fresh helper still loads its own instructions and any files it reads. To measure the savings, compare completed tasks of similar scope and count the main thread, switch helper and advisor together. Record total and cached input, output, handoffs, rework and the change in each provider's allowance. A cheaper model can save allowance even when token counts rise.

## OpenCode Go models

By the limit (2026-12-08): `agent-usage` swaps the costlier Go models for DeepSeek V4.1 Flash as Go's shared allowance fills: GLM-5.3 and Qwen3.7 Plus from 50 %, GLM-5.3 Flash and Qwen3.8 Flash from 75 % (`GO_SAVER`). DeepSeek V4.1 Flash and Hy4 Flash never step aside; at the 95 % threshold Go is skipped.

Only these six Go models are on (owner, 2026-12-08), each for the work it does best; every other Go model stays off.

| Model | Use |
|---|---|
| DeepSeek V4.1 Flash | Tests, small fixes, bug-finding, research |
| Qwen3.7 Plus | Research in long documents |
| Hy4 Flash | Docs and notes |
| GLM-5.3 | Simple build parts; main-thread takeovers on Go |
| GLM-5.3 Flash | Extra second-opinion reviews |
| Qwen3.8 Flash | Classification and structured extraction (small tasks, in turns with DeepSeek); all traffic of the 3-day check on it: 15.5 % of the weekly cap |

Capacity check (2026-12-08, from OpenCode's own token counts): all OpenCode traffic of the last 3 days (864 requests, free and Go), priced as if it all ran on one model, would use this much of Go's weekly cap: GLM-5.3 30.5 %, Qwen3.7 Plus 20.8 %, GLM-5.3 Flash 11.5 %, DeepSeek V4.1 Flash 2.8 %, Hy4 Flash 1.6 %. Per 5 hours that is about 1,100 requests on GLM-5.3, 1,700 on Qwen3.7 Plus, 3,000 on GLM-5.3 Flash, 12,000 on DeepSeek V4.1 Flash, 22,000 on Hy4 Flash. The allowance can carry the mix; `agent-usage` skips Go near its threshold anyway.

## Limits, in short
- **Claude Max / Pro:**
  - 5-hour window plus a weekly cap, counted in tokens.
  - Fable has its own weekly limit; Opus uses the pool faster than Sonnet.
- **Codex:**
  - 5-hour plus weekly windows, shared with ChatGPT Work.
  - Higher model and effort use the allowance faster, and no fixed count is published.
  - "ultra" effort is not documented: don't use it routinely.
- **Antigravity:**
  - One Gemini pool for all Gemini models: a 5-hour refill capped by a weekly ceiling.
  - Carbon uses it fastest. Claude models in Antigravity have their own pool.

## When reviews run (owner, 2026-12-09)
Each finished implementation, including a small fix, gets one independent review of its integrated revision. Give the reviewer the code, acceptance criteria and relevant tests. Record the reviewed commit. When a PR adds changes after that commit, review the added changes. Run real-data tests where available. A cheap additional opinion is optional and a strong review must cover the release revision.

## Parallel building
- One worktree and branch per part, with no shared files and one command that checks the part.
- Merge one part at a time and run the tests after each merge: renames across parts pass git
  silently. Check early with `git merge-tree`.
- The final reviewer checks the combined result, including the interfaces between parts.

## Sources
- Anthropic Fable page: https://www.anthropic.com/claude/fable
- CNBC on Fable 5.2: https://www.cnbc.com/2026/11/09/anthropic-claude-fable-5-2-mythos-5-2.html
- Claude Max plan: https://support.claude.com/en/articles/11049741-what-is-the-max-plan
- WebDev Arena: https://arena.ai/leaderboard/code/webdev
- Claude benchmarks (unconfirmed): https://www.morphllm.com/claude-benchmarks
- OpenAI models: https://developers.openai.com/api/docs/models
- OpenAI model selection: https://developers.openai.com/api/docs/guides/model-selection
- GPT-6.2 launch: https://openai.com/index/introducing-gpt-6-2-astra-sol/
- GPT-6.1 Terra launch: https://openai.com/index/introducing-gpt-6-1-terra/
- Codex usage: https://help.openai.com/en/articles/20001516-managing-usage-with-gpt-6-astra-in-work-and-codex
- Cross-model review: https://arxiv.org/html/2607.21656v1 and https://astralab.co/insights/cross-model-code-review
- Planner and executor: https://www.blackbox.ai/blog/orchestrator-executor-multi-agent-system-for-swe-tasks
- Worktrees: https://developer.upsun.com/posts/ai/git-worktrees-for-parallel-ai-coding-agents
- Gemini 4 figures: Google model pages and leaderboards, through the Gemini helper's grounded search (links were redirect URLs)
