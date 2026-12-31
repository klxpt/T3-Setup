# Task: OpenChamber headless install + trial checklist items 2 and 11

Answer the task, not a review of it. This is an environment probe task: install, connect,
record evidence. Write findings to a log file; do not refactor anything.

## Context

- Shared OpenCode service: `~/.local/state/opencode/service.json` (url + password, v2.5.1).
  A T3 Code session is riding it RIGHT NOW — do not restart it.
- Report: `reports/OpenChamber versus T3 Code.md`; checklist source:
  `research_notes/OpenChamber versus T3 Code/openchamber-round3-claude.md` §Trial gate
  checklist (items 2 and 11 are yours).
- Safety rule: connect OpenChamber with `OPENCODE_HOST` + `OPENCODE_SKIP_START=true` so it
  never restarts the shared server.

## Steps

1. Install the OpenChamber CLI (npm — check `npm view openchamber` / the report's
   install notes for the exact package name; if that fails, try the name from the report's
   source links and record what worked).
2. Item 11 — headless auth: `openchamber startup enable --api-only --port 3000` (adapt to
   the installed CLI's actual flags, `--help` is truth) with a password file, then from a
   non-TTY shell run `session create --port 3000 ...` style commands. Confirm the
   15-minute lockout is not hit by polling cadence. Use a scratch session in
   `%TEMP%\opencode\oc-trial` — do NOT prompt an existing session; zero model tokens.
3. Item 2 — CLI discovery: confirm the CLI can discover/connect to the desktop-managed
   instance (stored token + port from settings); record whether `--port` was needed.
4. Write everything to `research_notes/OpenChamber versus T3 Code/opencode-trial-log.md`:
   date, commands run (verbatim), outputs (trimmed), pass/fail per item, what surprised
   you, and the exact commands a human should rerun.

## Acceptance check

`research_notes/OpenChamber versus T3 Code/opencode-trial-log.md` exists with a dated
entry, verbatim commands, and an explicit PASS/FAIL/ERROR verdict for items 2 and 11.

Write RESULT.md next to TASK.md: what changed, how to verify, what's left open. Commit on
the branch this worktree is on.