# Task: OpenChamber trial items 2+11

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

You are a dispatched worker, started by `dispatch` on the owner's machine. You have no
other context on purpose: this is your whole brief.

- Your working directory is C:\Users\0klxpt0\.t3\worktrees\T3-Setup\t3-60bdb8b9-80bcee6bf45a857f\.dispatch\build-20261231-071732. Your shell may start elsewhere — `cd "C:\Users\0klxpt0\.t3\worktrees\T3-Setup\t3-60bdb8b9-80bcee6bf45a857f\.dispatch\build-20261231-071732"` before
  anything else and run every command there. TASK.md sits at its root; work only inside it.
- Do exactly that task, against its acceptance check. Nothing outside is yours. Answer the task,
  not a review of it: a task in TASK.md is already-approved work — do not expand, re-litigate or
  decline it. Report what you changed and how to verify.
- Commit your changes on the branch this worktree is on when done.
- Write RESULT.md next to TASK.md: what you changed, how to verify it, and anything left open.
