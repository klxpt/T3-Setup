Check out branch main (T3-Setup commits straight to main, as all earlier sessions did) and read the project's rules first (CLAUDE.md, docs/SPEC.md, README.md, docs/HANDOVER.md). Away mode is OFF: ask the owner what only they can decide, in one message at the start.

You are gpt-6.2-sol in Codex; for usage-limit checks you are `codex`: run `agent-usage --check codex`.

## Task (owner's question, unanswered so far)
"Could we also do the same thing we did with Claude, the advisoring, for Codex to lower token usage? Or anything that could lower Codex usage." Research it, tell the owner how much it could save (honest numbers, mark unverified ones), then implement what is worth it in T3-Setup.

## What the Claude version was (for reference)
`advisorModel: "opus"` in each Claude settings file (config/claude-settings.json), Sonnet 5.5 as main model, Haiku Explore agent (config/claude-explore.md), rule text in `bin/agent-usage` ("Claude models", RULE), docs notes. Anthropic's own numbers: about 12 % cost saving at best; each advisor call re-reads the whole transcript uncached (docs/MEMORY.md "Advisor").

## Done so far
Nothing for Codex yet. Only: Context7 library id resolved (`/openai/codex`, also `/websites/developers_openai`). Facts already verified this session:
- Owner upgraded Codex to ChatGPT Pro $100 on 2026-12-09: log shows plan `prolite`, ONE weekly window (10080 min), no 5-hour window; `agent-usage` reads it fine (0 % after upgrade). One Codex account only (second account = terms risk, owner agreed).
- Codex default is GPT-6.2 Sol at `medium` (chosen on Plus to stop weekly drain; Astra only for the hardest work). Revisit after a week (docs/BACKLOG.md).
- OpenAI help page: Fast mode uses allowance at 2.5x the Standard rate; Ultrafast (Astra, 6.1 Sol) 8x; "ultra" effort undocumented. Plus 5h estimates per message: Astra 6-50, Sol 17-180, GPT-6 Luna 350-3,000.
- Codex hook/provider wiring: config/codex-hooks.json, config/setup.py `codex()`, providers.json entry `codex` (threshold 0.85, model gpt-6.2-sol).

## Next
1. Research with Context7 (`/openai/codex`) and OpenAI docs: is there a Codex advisor/second-opinion mechanism, per-subagent model settings (`spawn_agent` models), `config.toml` keys (model, model_reasoning_effort, profiles, service tier / fast mode off, compaction, AGENTS.md size, web search/tool defaults), subagent defaults. Anything that lowers usage: effort defaults, Luna for small tasks, avoiding Fast/Ultrafast, shorter AGENTS.md (the generated global rule file is large: `~/.codex/AGENTS.md`, written by `agent-usage --install` from RULE in bin/agent-usage).
2. Measure, don't guess: size of the generated AGENTS.md in tokens (it is re-read every turn), and what the Codex session logs (~/.codex/sessions) say about usage per task if available.
3. Implement what pays, additively (config merges only add missing keys, config/setup.py `defaults()`): template under config/, `install.sh`/`check.sh` wiring, tests in tests/setup.py, rule text in `bin/agent-usage`, README/docs notes (HANDOVER, PROGRESS decision, MEMORY gotchas, BACKLOG).
4. After work: `bash -n install.sh`, `bash -n check.sh`, `python3 -I tests/setup.py`, `bin/agent-usage --self-test`, install (`install -m 755 bin/agent-usage ~/.local/bin/agent-usage`, `agent-usage --install`), `bash check.sh`; commit with the co-author line; push. Reviews only when they pay (new rule 2026-12-09): one cross-family review at the end if the change is big; testing always last.
5. Final reply to the owner in the owner's format: Needs you / Done / Heads-up, ending with the model history table.

## Commit range of the previous agent (skim it before going on)
df89eca..67bdd08 (d7e9866 advisor setup, 6ce7ef7 reviews only when they pay, 3813b0a Cursor note, 67bdd08 Codex Pro note). Not committed yet: nothing.

## Model history
| Model (app) | When | What it built |
|---|---|---|
| Claude Opus 5.5 (Claude Code) | 15:12 - 09/12 | reel transcripts, advisor setup, commit d7e9866 |
| DeepSeek V4.1 Flash (OpenCode) | 15:31 - 09/12 | first review and plan-limits research |
| Claude Opus 5.5 (Claude Code subagent) | 15:36 - 09/12 | final review |
| Claude Sonnet 5.5 (Claude Code) | 16:13 - 09/12 | review-limiting rules, commit 6ce7ef7 |
| Claude Sonnet 5.5 (Claude Code) | 16:26 - 09/12 | Cursor/Grok test, rollback, notes, commit 3813b0a |
| Claude Sonnet 5.5 (Claude Code) | 16:45 - 09/12 | Codex Pro check, notes, commit 67bdd08 |
| Claude Sonnet 5.5 (Claude Code) | 17:12 - 09/12 | handed the Codex usage-saving question to Codex |
