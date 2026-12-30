# Task: build `bin/loop` — the autonomous workflow runner

## Why

`bin/dispatch` is single-shot: one task → one worker → wait → print RESULT.md. The loop that
checks results, detects declines, re-routes, re-slices and runs acceptance checks lives in the
orchestrator's head today. `bin/loop` puts it in code so the workflow runs unattended:
"let it run and it keeps running, building, testing, re-dispatching on its own."

Read first: `docs/PLAN.md` (phase E — Autonomous runner, and the Bypass architecture section),
`bin/dispatch` (the whole file — you will call it as a subprocess), `tests/dispatch.py`
(its fake-shim pattern is your test template), `tests/e2e.py` (the decline classifier you copy).

## Deliverable

`bin/loop` — one stdlib-Python file, executable on Windows and Linux, no TTY required.
Subcommands:

- `loop add --title T --route R [--accept "cmd"] (--file brief.md | task text...)`
  Writes `queue/<stamp>-<slug>.json` next to the script's repo root:
  `{title, route, accept, brief (path, copied into queue/), attempts: 0, state: "pending"}`.
- `loop run [--limit N] [--timeout S]`
  Pop pending tasks oldest-first. For each attempt:
  1. Record `head0 = git rev-parse HEAD` of the repo.
  2. Run `dispatch --route R --title T --file <brief> [--timeout S] [-- --not <families>]`
     as a subprocess (resolve `dispatch` next to loop itself, else `shutil.which`).
     Capture stdout.
  3. Classify from ARTIFACTS, not prose (copy the classifier from `tests/e2e.py`):
     - new commit on the branch AND RESULT.md changed more than itself → `build`
     - no new commit, or only RESULT.md advanced → `decline`
     - new commit but RESULT.md is refusal/editorializing wording with no code → `editorialize`
       (treat like decline for retry purposes)
     - dispatch exited nonzero / no RESULT.md / timeout → `fail`
  4. On `build` with an `accept` command: run it inside the worktree; record `pass`/`fail`.
  5. On decline/fail: retry with `--not <family>` added (family from the dispatch stdout line
     `dispatch: R -> <provider> / <model>`: claude*→claude, gpt/codex→gpt, gemini/neon→gemini,
     else other), max 2 retries per task. On the second decline, append a re-slice block to the
     brief before the final retry: "Re-slice: describe the work as a bounded engineering task —
     one component, explicit acceptance check, neutral language, no adjectives."
  6. After max attempts without a build: `state: "parked"` with the evidence line.
  7. Append one run record per attempt to `<repo>/.dispatch/runs.jsonl` (schema below).
- `loop status` — table: queue entries (state, attempts, title) + last 10 run records.
- `loop --self-test` — offline, no cloud: fake `t3` and `agent-usage` shims on PATH (copy the
  pattern from `tests/dispatch.py`), a temp git repo, two queued tasks — one whose fake worker
  commits a file (build), one whose fake worker writes only RESULT.md (decline). Assert:
  retry happened with `--not`, records written, park after max attempts, status renders.

## Run-record schema (exact — the GUI and tests/workflow.py read this)

One JSON object per line in `<repo>/.dispatch/runs.jsonl`:

```json
{"ts": "ISO8601", "task": "title", "route": "build", "provider": "codex", "model": "gpt-5.6-luna",
 "framing": "n/a", "outcome": "build|decline|editorialize|fail|parked", "attempt": 1,
 "duration_s": 123, "tok_s": null, "acceptance": "pass|fail|none", "worktree": "...",
 "branch": "...", "evidence": "one line"}
```

`tok_s` stays null for now (the loop does not measure it). `framing` is `n/a` unless set.

## Hard constraints

- Python stdlib only. Windows AND Linux (pathlib, no backslashes, no .cmd).
- Do NOT modify `bin/dispatch`, `tests/e2e.py`, `tests/dispatch.py`, `bin/strata-panel`,
  `install.ps1`, `install.sh`, `README.md`, `docs/PLAN.md`. Call dispatch as a subprocess;
  COPY the classifier into loop. (`.gitignore` may gain `.dispatch/` entries if missing.)
- Your own test file: `tests/loop.py` (unittest, fake shims, temp repo — same style as
  `tests/dispatch.py`). It must pass on a clean checkout with no cloud access.
- Queue dir and runs.jsonl live under the repo's `.dispatch/` (untracked).

## Acceptance check

`python tests/loop.py` → all green. `bin/loop --self-test` → passes.
`bin/loop status` renders without a queue. Run both from the worktree root and from another cwd.
