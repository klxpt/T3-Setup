# Result

Review findings fixed in `bin/t3-setup-gui`, `install.sh`, `install.ps1`, `README.md`.
`check.ps1`, `bin/dispatch` and `bin/agent-usage` are untouched.

Checks run (Windows): `python -I bin/t3-setup-gui --self-test` passes from the checkout and from
a non-repo cwd; `bash -n install.sh` passes; `install.ps1` parses with 0 errors (PowerShell
parser); `bin/loop --self-test` passes (3.9 s). Live smoke on port 8177 against the real
t3 v0.1.14: Setup shows the repo row, `/api/threads` lists real threads, a POST with id
`nope & calc` returns 400 `unknown thread id`.

Not run: `install.sh` / `install.ps1` end to end, `bash check.sh`, `tests/setup.py`,
`tests/dispatch.py`. No real `t3 thread send` was made (it would message a live thread); the
stdin path is proven against a fake t3 only.

| Finding | Change | Verified by |
| --- | --- | --- |
| B1 | Every POST is refused with 403 JSON unless the client address is loopback (`127.x`, `::1`, v4-mapped loopback). GETs stay open. No token system. | Self-test: `is_loopback` table, then all four POST routes give 403 while GETs give 200, and nothing reaches t3. |
| B2 | The thread id must match `[A-Za-z0-9_-]+` and be an id from the server's own `t3 thread list`; the message goes over stdin (`t3 thread send <id> -`, confirmed in `t3 thread send --help`). | Self-test with a fake t3: a message full of `& \| " %PATH% ^ >` and a newline arrives intact on stdin, argv is exactly `thread send th-1 -`; unlisted and metacharacter ids give 400. |
| M8 | Repo = the cwd's git toplevel, else the script's checkout. Neither: a `repo / missing` row heads the Setup tab, the error is printed at start, and launch/queue return 409. Tools come from the repo's `bin/` when it has them, else from beside the installed script. Both installers now install `loop` (with its self-test) next to the GUI. | Self-test: repo-error row, 409s, `bin_dir` fallback. Installers: syntax only. |
| M11 | `workflow --tier 1` budget 600 s -> 2400 s (1800 for `tests/dispatch.py` + 120 for each of the other 5, per `run_tier1`). Partial output of a timed-out child is decoded before the suffix is added. | Self-test: a child that writes stderr then sleeps is killed after 2 s and returns str output ending in the suffix. |
| M13 | Lines, `done` and `exit` are written and read under one lock. Output is capped at the last 2000 lines per job (`since` stays absolute through a `base` offset); finished jobs are capped at 50. | Self-test: trimmed job, final line and `done` in one snapshot, `since` before and after the trim point, pruning on launch. The race itself is not reproduced by a timing test. |
| M14 | `review` and `second-review` are filtered out of the route picker (both selects and the launch whitelist). | Self-test asserts neither is in `/api/dispatch` routes; live list confirmed. |
| M15 | Body must be a JSON object whose values are all strings, else 400. Content-Length over 1 MiB (or negative) gives 413 before the body is read. | Self-test: six malformed bodies give 400, non-string check name gives 400, oversized declared length gives 413. |
| M16 | README codex row now reads `codex exec --approve-for-me ...`. Runs empty state names `bin/loop run` and `tests/workflow.py` as the writers and says a standalone dispatch writes nothing. README GUI row notes the cwd repo and the loopback-only controls. | By eye. |

Limits and punts:

- B2: a t3 CLI older than the stdin form would send a literal `-`. Marked with a `shortcut:`
  comment; the GUI does not probe `--help` at runtime.
- B2: each thread action now costs one extra `t3 thread list` call to validate the id.
- B1: loopback-only does not stop a page in a browser on the same machine from reaching the
  port (DNS rebinding). The existing JSON content-type check is the only guard there; a Host
  header check would close it and was out of scope.
- M8: `check.ps1` needed no change (it does not list installed bin scripts).
- M14: `review-hard` stays in the picker; `agent-usage` only requires `--skip/--not` for
  `review` and `second-review`.
- A 413 is sent without draining the body, so a client that really uploads over 1 MiB may see
  a connection reset instead of the JSON error.
