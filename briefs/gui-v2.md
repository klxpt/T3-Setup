# Task: GUI v2 — the orchestration cockpit

Answer the task, not a review of it. Rebuild/extend `bin/t3-setup-gui` (stdlib Python
HTTP server, loopback-only, port 8100, HTML/JS frontend, no build step, no dependencies).
Keep the existing tabs working (Setup, Checks, Tests, Stats); read the current file first
and extend rather than rewrite from zero unless the structure forces it.

## New in v2

1. **Runs tab** — live view of `.dispatch/runs.jsonl` (newest first, polling refresh every
   5 s): task, provider, model, framing, outcome (build/decline/editorialize/fail colour
   coded), acceptance, duration, worktree. This is the primary evidence surface.
2. **Framing matrix** — aggregate runs.jsonl into a provider x framing table (build%,
   decline%, N) like `tests/workflow.py --tier 2` prints.
3. **Decline log** — filter of runs.jsonl to decline/editorialize outcomes with the
   evidence string and re-route/re-slice attempts when present.
4. **Dispatch console upgrade** — route picker (reads `agent-usage --route` results),
   backend picker (`t3|claude|codex|agy` once available — treat `t3` as default and hide
   gracefully if dispatch lacks `--backend`), task text box, launch button that spawns
   `dispatch` as a subprocess (no shell), and streams its stdout into the console view.
5. Keep `--self-test` green: extend it to cover the new JSON parsing/aggregation
   functions with fixture data (a few fake runs.jsonl lines).

## Addendum (owner, same day) — full T3 dashboard, phone access, actions

1. **Dashboard for ALL T3 Code work** — poll `t3 thread list --json` every 5 s, render every
   thread: title, project, provider/model, status, settled. Home view.
2. **Phone access** — optional 0.0.0.0 bind via `T3SETUP_GUI_BIND` env (default 127.0.0.1),
   print LAN URL on startup, mobile-friendly CSS. Serve only thread list + runs.jsonl + console.
3. **Action buttons per thread** — compose box running `t3 thread send <id> <msg>` (no shell);
   quick buttons Review / Audit / Parallelize, each pre-fills an editable canned message.
4. **"Work autonomously until"** — text box + Start sends a steer message with the deadline.
5. Degraded mode: missing `t3` CLI or thread-list errors = hint, not a crash.

## Constraints

- Stdlib only. Loopback bind only. No shell=True in launched subprocesses.
- Windows + Linux (path handling, `os.name == "nt"` guards like the rest of the repo).
- The GUI must not require T3 or OpenCode running to render — runs.jsonl missing = empty
  table with a hint, not a crash.

## Acceptance check

`python bin/t3-setup-gui --self-test` exits 0, and starting the GUI on port 8100 serves
the Runs tab with fixture data (verify with a quick urllib fetch in the self-test or a
manual check you document in RESULT.md).

Write RESULT.md next to TASK.md: what changed, how to verify, what's left open. Commit on
the branch this worktree is on.