# RESULT — GUI v2 orchestration cockpit

Extended `bin/t3-setup-gui` (stdlib HTTP server, loopback :8100, no deps, no build step).
All five existing tabs still work; the changes are additive.

## What changed (all in `bin/t3-setup-gui`)

1. **Runs tab (new)** — primary evidence surface, polls `/api/runs` every 5 s (poll stops when
   you leave the tab). Three views off `.dispatch/runs.jsonl`:
   - **Runs table**: task · provider · model · framing · outcome (colour-coded
     build=green, decline=amber, editorialize=orange, fail=red) · acceptance · duration · worktree,
     newest first.
   - **Framing matrix**: `framing_matrix()` aggregates provider × framing into build/decline/edit/fail %
     + N, same shape as `tests/workflow.py --tier 2`.
   - **Decline log**: `decline_log()` filters to decline/editorialize, newest first, showing the
     `attempt` number (the loop's re-route/re-slice retries land as repeated records with a rising
     attempt) and the evidence string.
2. **Dispatch console upgrade** — new "Launch dispatch" card: route picker, backend picker, task
   box, Launch button. `/api/launch` spawns `dispatch` as a subprocess (`sys.executable -u … dispatch
   --route <r>`, no shell), brief on stdin; stdout+stderr stream live into the console via
   `/api/launch/stream?job=…&since=…` (1 s poll). `-u`/`PYTHONUNBUFFERED` makes it stream instead of
   dumping at exit.
   - Backend picker offers `t3|claude|codex|agy`; `t3` is default. It's **hidden** when
     `bin/dispatch` has no `--backend` (which is the case today — `backend_supported()` reads the
     source), and the flag is only added for a non-`t3` backend when supported.
3. **Route picker source** — routes come from `route_names()`, which reads the `ROUTES` keys out of
   `bin/agent-usage` (+ `small-public`). **Decision:** I did *not* call `agent-usage --route` for a
   live preview because it mutates rotation state (`~/.cache/agent-usage/routes.json`, increments a
   round-robin counter); reading the source has no side effects. Static `ROUTES` list is the
   fallback if the file can't be parsed. This picked up `review-hard` automatically (19 routes).
4. **Hardening** — `load_runs()` now skips valid-JSON-but-not-dict lines. `do_POST` rejects any body
   whose `Content-Type` isn't `application/json` (415) — blocks a cross-origin form POST to the
   worker-spawning endpoints. `/api/launch` whitelists route (against `route_names()`) and backend
   (against `BACKENDS`). Missing `runs.jsonl` → empty tables with a hint, no crash.
5. **`--self-test`** extended: fixture `runs.jsonl` with 4 valid records across the four outcomes +
   blank/malformed/non-dict junk lines; a fake `bin/dispatch` shim; asserts for `/api/runs`
   (count, newest-first, matrix %, decline log), the live-streaming launch (fails if output is
   buffered), backend-flag-omitted-when-unsupported, non-JSON POST → 415, bad route/backend → 400,
   and missing-runs-file → empty.

Also updated the stale tab list in the module docstring (five → six tabs) and in `README.md`
(two lines: the command table and the file index) to include Runs — these named the tab set,
which my change altered.

## How to verify

- `python bin/t3-setup-gui --self-test` → `self-test passed`, exit 0. This is the install gate
  (`install.sh` / `install.ps1` both run it).
- Manual (confirmed here with python urllib, not curl): with a fixture at `.dispatch/runs.jsonl`
  (gitignored — `git check-ignore` confirms), `python bin/t3-setup-gui --port 8100`, then
  `urllib.request.urlopen('http://127.0.0.1:8100/api/runs')` returns `{runs, matrix, declines}`
  newest-first with correct percentages; `/api/dispatch` reports `backend_supported: false`
  (so the backend picker hides) and 19 routes incl. `review-hard`; `/` contains the Runs tab and
  launch console. The stray test server was killed and port 8100 left clear.
- JS validated: extracted the `<script>` block and ran `node --check` → OK (the self-test only
  checks HTML markers, so this guards the four existing tabs against a JS syntax error).
- Repo checks run: `python -m py_compile bin/t3-setup-gui`, `python -I tests/dispatch.py`,
  `python bin/dispatch --self-test` — all pass.

## Left open

- The backend picker is hidden until `bin/dispatch` grows a `--backend` flag (not in scope here).
  When it does, the picker shows automatically — no GUI change needed.
- Live launching a real dispatch spawns a paid cloud worker and streams for up to its timeout
  (3600 s default); the console handles that, but I did not trigger a real cloud launch from here.
- `python -I tests/setup.py` fails on this worktree (15 errors, all "Could not determine home
  directory"): it runs `config/setup.py` under `-I` isolated mode which strips the env, and HOME
  can't be resolved on Windows. **Pre-existing and unrelated** — it exercises `config/setup.py`,
  not the GUI (no reference to `t3-setup-gui`), and my change doesn't touch it. `bash check.sh`
  and `tests/workflow.py` weren't run (nothing here touches them).
