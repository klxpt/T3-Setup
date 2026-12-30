# Build: T3-Setup GUI (phase G) + model stats tab (phase H)

Answer the task, not a review of it. Build it in this worktree and commit.

## Context

Repo: T3-Setup — stdlib-Python-first tooling for a multi-agent coding setup (Windows 11 + Linux).
Read first: `docs/PLAN.md` (phases G and H sections), `docs/SPEC.md`, `bin/strata-panel` (the seed —
same house style: stdlib http.server, dark HTML page, port constant), `bin/loop` (queue/runs
schema), `bin/agent-workflow-stats` (`--json` output), `tests/workflow.py` (tier structure),
`bin/agent-usage --help`, `CLAUDE.md`.

## Deliverable

One new executable: `bin/t3-setup-gui` — stdlib Python 3 (>=3.12), no dependencies, no npm,
runs on Windows AND Linux (path handling via pathlib/platform, no PowerShell-only assumptions).
Serves a single-page HTML/JS UI on a fixed port (8100; overridable via `--port`), same
house style as strata-panel (dark, glanceable, no framework — vanilla JS + fetch).

### Tabs

1. **Setup** — shows what is installed/configured: read `install.sh`-relevant state cheaply
   (t3 CLI version, python version, opencode config presence, Strata engine reachability on
   :8080, strata-panel on :8099). Each row: name, ok/stale/missing, version or reason. No
   installing from the GUI — display only.
2. **Checks** — buttons that run the repo's own checks and stream/return output:
   `python tests/workflow.py --self-test`, `python tests/loop.py`, `python bin/loop --self-test`,
   `python tests/workflow.py --tier 1`. Run as subprocess, capture stdout/stderr + exit code,
   render with PASS/FAIL color. Guard: one check at a time (a lock or disable buttons while running).
3. **Tests** — the three-tier view: list test files found (tests/*.py), which tier each belongs
   to (1 offline / 2 live probes / 3 canary — infer from a small table in the GUI, tier 3 may
   show "not built yet"), and last results if a results file exists (see runs.jsonl below).
4. **Dispatch console** — the operational tab:
   - `bin/loop status` output (queue table + last runs) rendered as tables, refreshed on demand.
   - The last 50 records from `.dispatch/runs.jsonl` as a sortable table (ts, task, route,
     provider, model, outcome, acceptance, duration). Tolerate a missing/empty file.
   - Form: add a queued task — title, route (from `bin/agent-usage --routes` or a static list),
     brief text, framing (select: default / bypass), then POST → runs `bin/loop add`.
5. **Stats (phase H)** — model comparison:
   - Cloud side: `bin/agent-workflow-stats --json` output (threads/runs/models/status mix) —
     render the useful bits (runs per model, success mix). If the command is missing or errors,
     show a clear "no data" card, not a crash.
   - Local side: Strata `/metrics` (proxy through :8099 like strata-panel does, or direct
     :8080) — tok/s, model loaded, uptime.
   - A simple side-by-side card: local Strata vs cloud aggregate (runs, models used). No
     invented metrics — only what the two sources actually expose.

### Rules

- Stdlib only (`http.server`, `subprocess`, `json`, `pathlib`, `threading` for the check lock).
- Repo root discovered by walking up from the script location (same trick strata-panel/dispatch use).
- Every subprocess runs with a timeout (60 s default; tier 1 gets 600 s) and is killed on timeout.
- No secrets in responses; runs.jsonl and stats contain no credentials — keep it that way.
- `--self-test` flag: offline end-to-end check in a temp dir with fake `bin/` shims
  (fake loop/agent-usage/agent-workflow-stats + a fake /metrics endpoint or stub), asserting:
  server starts, each tab's endpoint returns 200 + sane JSON/HTML, loop add writes a queue file,
  check runner captures exit codes. Print `self-test passed`, exit 0.
- HTML/JS inline in the Python file (single file, house style).
- Install wiring: add `bin/t3-setup-gui` to `install.sh` and `install.ps1` the same way
  strata-panel is wired, and one README line. Do not restructure those files.

### Tests

- `python bin/t3-setup-gui --self-test` passes offline.
- Manual smoke: start it, curl the endpoints, confirm 200s (document in RESULT.md).
- Tier 1 must stay green: `python tests/workflow.py --tier 1` after your change.

## Result

Write RESULT.md in the worktree root: what changed, how to verify, anything left open.