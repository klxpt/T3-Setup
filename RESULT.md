# Result: direct-CLI dispatch backends

## Changed
- `bin/dispatch`: new `--backend t3|claude|codex|agy` (default `t3`).
  - `start_cmd()` builds the worker command per backend; `dry_line()` builds the `--dry-run` line.
    The t3 command and dry-run line are byte-identical to before.
  - `dispatch()` keeps the shared part (route pick, worktree add, gc, TASK.md, HEAD-moved warning,
    RESULT.md print, now in `finish()`); `run_t3()` is the old thread start + settle poll;
    `run_backend()` runs the CLI with cwd = worktree, prints `dispatch: backend <name>` instead of
    `dispatch: thread <id>`, and on `--timeout` kills it and prints
    `dispatch: timeout after Ns; backend <name> killed` (same prefix `bin/loop` matches).
    CLI output goes to stderr so stdout keeps the `dispatch:` + RESULT.md contract. The timeout (and
    Ctrl-C) kills the whole process tree (`taskkill /T /F` on Windows, process group on POSIX): killing
    only the `.cmd` shim left the node worker running and holding the caller's stderr pipe. Stdin is utf-8.
  - Flags (verified with `--help`): claude `-p --permission-mode bypassPermissions`; codex-cli 0.177 has
    no `--full-auto`, so `exec --sandbox workspace-write --approve-for-me --add-dir <git common dir> -C <wt> -`
    (`--add-dir` so a worktree can commit into the main repo's `.git`); agy
    `--dangerously-skip-permissions -p <contract>`.
  - Deviation: claude and codex get the contract on **stdin**, not as an argv string — on Windows they are
    npm `.cmd` shims and cmd.exe truncates a multi-line argument at the first newline. agy is a real exe,
    so its contract rides in argv as the brief asks.
  - Self-test asserts each backend's command list, the unchanged t3 command, and the dry-run lines.
- `tests/dispatch.py`: fake `claude` CLI shim; two new tests: `--backend claude` runs in the worktree with
  the utf-8 contract on stdin and no T3 thread; `--timeout 2` with a hanging grandchild returns promptly,
  prints the timeout line and the finish section (fails in 120s if only the shim is killed: checked).
- `README.md`: one commands-table line per backend.
- `docs/HANDOVER.md`: dated 2026-12-31 entry (what and why).

## Verify
- `python bin/dispatch --self-test` -> `self-test passed`
- `python bin\dispatch --route build --backend codex --dry-run "test"` -> prints
  `... && cd <wt> && codex.CMD exec --sandbox workspace-write --approve-for-me --add-dir <repo>\.git -C <wt> - < <contract>`
- Same with `--backend t3|claude|agy` (all four checked).
- `python tests/dispatch.py` OK (8 tests); `python tests/workflow.py --tier 1` 6 passed, 0 failed.

## Open
- No live direct-CLI dispatch run (owner's credits, per the brief).
- The route pick's model is printed but not passed to the CLI (route provider and `--backend` can differ);
  the CLI uses its own default model.
- `claude --permission-mode bypassPermissions` may be refused when run as root on Linux.
- `bash check.sh` not run here (Windows worktree).
