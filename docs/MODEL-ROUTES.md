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
- `--not claude|gpt|gemini` keeps a review away from the author's model family; `--skip <provider>`
  counts a provider as full (a subagent just stopped there on a usage limit).
- The limit watchdog sees only main threads: the parent agent continues a subagent that stopped
  in the same child thread (`t3_thread_configure` to the new model, then `t3_thread_send` with the
  brief and a self-contained summary of its progress), so its context and worktree carry over
  (limit: `--skip` its provider; other error: once more on the same model, then the next pick).
- Built-in subagents route too (Claude's Explore and general-purpose `Agent`, Codex's own): when
  the route names another provider, use `delegate_task` instead. OpenCode Go's models share one
  allowance, and `agent-usage` tracks it as one, so a Go pick spends the same pool.

## Tasks

| Task | Tier 1 (in turns) | Then | Why |
|---|---|---|---|
| plan | Opus 5.5 high · GPT-6.2 Astra medium | Gemini 4 Carbon high | The planner decides the result: orchestrator + executor beat the executor alone, 69.7 vs 58.4 on Terminal-Bench 2.0 (Blackbox) |
| build | Opus 5.5 medium · GPT-6.2 Sol medium · Gemini 4 Neon high | - | Comparable everyday coding: Opus SWE-Bench Pro 89.9 % (unconfirmed); Sol is OpenAI's Codex default, within 0.5 points of Astra on FrontierCode 2.0 at one fifth of the cost; Neon is Gemini's agentic all-rounder (Terminal-Bench 4.1 65.2 %) |
| debug | GPT-6.2 Astra high · Opus 5.5 high · Gemini 4 Carbon high | - | The deepest reasoner of each family |
| review | GPT-6.2 Astra · Opus 5.5 high · Gemini 4 Carbon high | - | A reviewer at least as strong as the author, from another family. Greptile: Opus 4.7 found 53.7 % of bugs in its own family's code vs 60.0 % in another's; GPT 5.5 went from 50.5 % to 62.0 % |
| ui | Opus 5.5 high · Gemini 4 Carbon high | GPT-6.2 Astra | WebDev Arena: Claude leads (Fable 1838, Opus tops design-to-site), Carbon 1768, Astra-class 1764 |
| spec | Fable 5.2 high · Gemini 4 Carbon high · GPT-6.2 Astra high | Opus 5.5 | The strongest reasoner of each family; no direct spec benchmark found |
| tests | DeepSeek V4.1 Flash (OpenCode Go) | Gemini 4 Hydrogen · Sonnet 5.5 · GPT-6.2 Sol low | Cheap and fast first. Sonnet: Terminal-Bench 4.0 70.6 %; Hydrogen: 57 % with a low quota cost |
| research | DeepSeek V4.1 Flash | Gemini 4 Hydrogen · GPT-6 Luna low, then Haiku 5.5 | All have 1M context. Hydrogen is fast and multimodal; Luna is the cheapest OpenAI model |
| visual | Gemini 4 Hydrogen · GPT-6.1 Terra | Sonnet 5.5 | Native multimodal. Terra is OpenAI's visual and computer-use model |
| small | DeepSeek V4.1 Flash | Haiku 5.5 low · GPT-6 Luna low · Gemini 4 Hydrogen low | Cheapest. Haiku is weak at agentic work (Terminal-Bench 39 %), so it gets only small, precise tasks |
| docs | DeepSeek V4.1 Flash (OpenCode Go) | Gemini 4 Hydrogen · GPT-6 Luna low, then Haiku 5.5 | Go has the most room; writing notes needs little reasoning |
| second-review | DeepSeek V4.1 Flash | Sonnet 5.5 · GPT-6 Luna · Gemini 4 Hydrogen | A cheap extra opinion from a fourth family, on top of the main review |
| build-simple | DeepSeek V4.1 Flash · GPT-6.2 Sol medium · Gemini 4 Neon high | Sonnet 5.5 | Small, well-specified parts; turns spread them over Go, Codex and Antigravity |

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

## Parallel building
- One worktree and branch per part, with no shared files and one command that checks the part.
- Merge one part at a time and run the tests after each merge: renames across parts pass git
  silently. Check early with `git merge-tree`.
- Every part is reviewed by a model from another family.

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
