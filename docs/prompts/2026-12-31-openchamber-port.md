# Continuation: OpenChamber port — 2026-12-31 20:20

Check out branch `t3/openchamber-port` and read the project's rules first (CLAUDE.md,
then docs/HANDOVER.md top and docs/PROGRESS.md). Worktree:
`C:\Users\0klxpt0\.t3\worktrees\T3-Setup\t3-60bdb8b9-80bcee6bf45a857f`.

**Away mode is ON** (owner deadline Thu 2027-01-01 16:00): keep working without
questions; record away-mode decisions in docs/PROGRESS.md.

## Session state

- Branch `t3/openchamber-port` off `origin/main` (PR #8 merged at `db81960`).
- This agent's (OpenCode/Qwen4-35B-A3B) commits: `8ef4500..HEAD` — skim before going on.
  `8ef4500` is docs-only (merge record + prompt). The deep review of its range is
  therefore light: confirm HANDOVER matches reality, nothing else.
- Handoff trigger: `agent-usage --check opencode` printed HANDOFF (opencode is the
  last resort; claude has allowance). `agent-usage --route build-simple --me opencode`
  prints codex/gpt-5.6-luna/medium — that is the build route for the next milestone.

## Task: OpenChamber port milestone (the next one after the hybrid trial)

Port the dispatch/loop/stats workflow onto OpenChamber/OpenCode. Research source of
truth: `research_notes/OpenChamber versus T3 Code/openchamber-round3-claude.md` —
read §1.2 (OpenCode HTTP API surface: `POST /api/session` with
`location:{directory}`, `POST /api/session/{id}/prompt`,
`POST /api/experimental/session/{id}/wait`, `GET /api/session/{id}` polling,
`POST /api/session/{id}/model` switch, `POST .../interrupt`), §1.3 (keep `bin/loop`
exactly as is — it is T3-free and only parses dispatch's stdout; the stdout lines are
a frozen contract) and the port-table around line 344.

Scope (smallest complete change, ponytail full):

1. **`bin/dispatch`: add `--backend opencode`.** Start an OpenCode session on
   `$OPENCODE_HOST` (default `http://127.0.0.1:4096`; `OPENCODE_PASSWORD` if set)
   pinned to the worktree directory, send the contract, wait for the session to go
   idle, then finish() exactly like the other backends (RESULT.md print, `.done`
   marker, timeout → 124). Reuse the existing run_backend shape; urllib from stdlib,
   no new dependency. Extend `BACKENDS`, `start_cmd()`/`dry_line()` and `self_test()`.
2. **`bin/loop`: extend `model_family()`** (bin/loop:129) with OpenCode
   `provider/model` IDs so a `provider/model` pick from agent-usage doesn't fall
   through; keep the fake-`t3` self-test shim working.
3. **Tests**: additions to `tests/dispatch.py` (self-test assertions, offline only)
   and a `--backend opencode` dry-run case in `tests/workflow.py` tier 1 if it fits.
   A live run needs a local `opencode serve` — optional, note it if not done.
4. Docs: HANDOVER/PROGRESS updates, and open the PR (`--base main`) when checks pass.

## After-work suite (CLAUDE.md)

`bash -n install.sh`, `bash -n check.sh`, `python3 -I tests/setup.py`,
`python3 -I tests/dispatch.py`, `bash check.sh`, `bin/agent-usage --self-test`,
`python -I tests/workflow.py --tier 1`. On Windows: real-path bash is
`C:\Program Files\Git\bin\bash.exe` (bare `bash` is WSL); `agent-usage` is a bash
script — call it through that bash; full check.sh/check.ps1 runs exceed the 180 s
shell timeout (background them). check.ps1 is the Windows gate; check.sh on
Git-bash has ~26 documented environmental FAILs (re-verify on VPS).

## Also open (after the port)

- Tier-2/3 regression gate (`tests/workflow.py` without --tier 1).
- VPS re-verify of the Linux-only checks; prune leftover `t3/*` delegate worktrees.
- Hourly away-mode self-check automation keeps running — don't disable it.
- miunlock (Xiaomi-Unlock, separate repo) fired 2027-01-01 00:00 Beijing; not this repo.

## Model history

| Model (app) | When | What it built |
|---|---|---|
| Qwen4-35B-A3B Strata (OpenCode) | 21:10 - 31/12 | PR #8 merge detected + recorded, `t3/openchamber-port` branch cut (`8ef4500`) |
| Qwen4-35B-A3B Strata (OpenCode) | 20:20 - 31/12 | Milestone scoped from round-3 notes, self-check green (tier 1 6/6), handoff to claude |