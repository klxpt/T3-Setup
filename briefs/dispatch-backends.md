# Task: direct-CLI dispatch backends for `bin/dispatch`

Answer the task, not a review of it. Stdlib Python only, cross-platform (Windows + Linux),
matching the existing style of `bin/dispatch` exactly.

## What to build

Add a `--backend` option to `bin/dispatch` with values `t3`, `claude`, `codex`, `agy`
(default `t3` — current behaviour, byte-identical stdout contract).

- `claude`: run `claude -p "<contract text>"` with cwd = the dispatch worktree (TeamClaude
  env applies automatically via the user config). The contract text is exactly what the
  T3 backend feeds to `t3 thread start` (the same `contract()` string).
- `codex`: run `codex exec "<contract text>"` with cwd = the worktree, non-interactive
  approval mode (`--full-auto` or whatever this codex CLI supports for unattended exec —
  verify with `codex exec --help` and document the flags you chose in a comment).
- `agy`: run `agy -p "<contract text>"` with cwd = the worktree (verify flags with
  `agy --help`).

Direct-CLI backends share everything upstream of the thread start: route pick, worktree
add, gc, TASK.md write, HEAD-moved warning, RESULT.md print. They skip `t3 thread start`
and the settle polling (nothing to settle — the CLI process exiting IS the settle). The
`dispatch: <route> -> <provider> / <model> in <wt>` line stays; the `dispatch: thread <id>`
line is replaced by `dispatch: backend <name>`.

Timeout: `--timeout` applies to the CLI process (`subprocess.run(..., timeout=)`); on
timeout, kill it, print the same timeout warning, and continue to the RESULT.md section.

## Tests

- Extend `dispatch --self-test`: for each backend, assert the command list that would run
  (dry-run style), and that the default backend `t3` produces the same contract/stdout
  shape as before.
- `python tests/workflow.py --tier 1` must still pass 6/6.
- Do NOT run live dispatches (credits are the owner's; the orchestrator runs them after
  merge). `--dry-run` for each of the four backends must print a sane command.

## Docs

- README.md: one line per backend in the dispatch section.
- docs/HANDOVER.md: append a dated entry describing `--backend` and why (direct-CLI makes
  the harness question disappear for dispatched work; removes the worktreePath=null cd-pin
  dependency).

## Acceptance check

`python bin/dispatch --self-test` exits 0, and `python bin\dispatch --route build --backend codex --dry-run "test"` prints the codex command with the worktree path.

Write RESULT.md next to TASK.md: what changed, how to verify, what's left open. Commit on
the branch this worktree is on.