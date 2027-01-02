# Backlog

- 2027-01-02 · **`check.sh` "dispatch self-test" is PATH-dependent** (`check.sh:54` ran bare `dispatch --self-test`): in the VPS scratch clone it fails with `command not found` because the installed shim is off PATH there, while `python3 -I bin/dispatch --self-test` passes directly. Environmental, not a code bug, but a fresh host would hit it too. **Fix in flight:** codex gpt-5.6-luna routed it as a one-liner (`python3 -I "$(dirname "$0")/bin/dispatch" --self-test`, `378bbbe`), independent review PASS, PR #15 open — delete this entry when merged. Found during the Linux glob-fix verification (PR #14).

- 2027-01-02 · **Pending delta re-review: watchdog hardening** (`c79cf05^1..4f3e79b`, the PR #1 range: tmp cleaner + memory watchdog hardening by Claude Opus 5.5 (`c79cf05`, `7f92153`) and GPT-5.6 Luna (`9fbdd7f`, `4f3e79b`)). The strong review route (`--route review --skip claudeAgent,codex --not claude,gpt`) printed "no provider left" (claude + gpt authored every code commit; retested 2027-01-02), so no reviewer was self-started. Quality backfill, not a gate — the hardening is installed and running. Retry the route when a provider slot frees; findings go to a follow-up fix.

- 2027-01-02 · **Pending delta re-review r3** of `a0515f1..1da19e3` (the r2-fix round: intervening-user idle carry, reserve occupied-by-marker, UTF-8 RESULT.md freshness). The strong review route (`--route review --skip claudeAgent,opencode,opencode-free,antigravity,codex --not claude,gemini,gpt`) printed "no provider left" — all four providers authored in the closeout range — so no reviewer was self-started; retested post-merge (after PR #12 landed as `6713208`), still exhausted. The merge is done, so this is now a quality backfill, not a merge gate: run the route from `Documents/Coding/T3-Setup` (Git Bash) when a provider slot frees or the owner approves a judgment `--skip`; findings go to a follow-up fix. Found during the closeout.

- 2027-01-02 · Accepted limits from the closeout review rounds (deliberately left, each small): (1) an empty-prompt ack from the opencode server makes the run time out 124 instead of failing fast (fail-safe, but slow to notice); (2) byte-identical RESULT.md recreation between probes false-fails the freshness check (recreated file has a new mtime but identical content/hash); (3) no dedicated offline test for the e2e `.done` mtime check (`tests/e2e.py`) — only live-probe coverage; (4) the e2e opencode probe checks branch placement inline instead of reusing the `tests/workflow.py:404` helper. All from the Sol review rounds; fix opportunistically with the next e2e change.



- 2027-01-02 · `dispatch --backend opencode` audit findings 2-10, deferred (report-only) after finding 1 (premature-success inbox race, `dfd1cdd`) was fixed. The W2 worker's audit text is not in the repo; these are reconstructed from the `fake_oc` test comments in `tests/dispatch.py` (~line 402+), so numbering is not the worker's. Each is small and none blocks PR #12; fix in one follow-up commit with the tests pinning the new behaviour: **in flight** — codex gpt-5.6-luna routed as one worker on `fix/opencode-error-handling` off main (worktree isolation), each finding pinned by a test; PR #17 open (`c65c670`, 50/50 green, independent review CLEAN) — delete when merged:
  - A bare JSON string or list body from `POST /api/session` crashes `run_opencode` with an uncaught `AttributeError` on `.get` (the `except` has no `AttributeError`). `test_opencode_non_json_and_idless_create` deliberately does not pin it.
  - A failed prompt POST orphans the created session: no interrupt or delete is sent and the session id is never printed, so a half-started session stays on the server.
  - Every create/prompt failure (401, 500, 502) is printed as "unreachable or refused" with exit 127; a reachable server that returns an error is mislabelled and the worktree is left without a `.done` marker (gc keeps it, by design, but the owner sees no hint).
  - `wait` errors (404 session unknown, 503 refused) are swallowed and polled again until `--timeout`, then interrupted (124); a 404 should fail fast instead of burning the whole timeout.
  - A failing `/interrupt` on timeout is swallowed, so the session may keep running and editing the worktree after dispatch exits 124; the failure is not reported.
  - Idle with no RESULT.md exits 0 with only "worker wrote no RESULT.md" in stdout; callers that check the exit code alone treat it as success.
  - `oc_active` decides "running" by session-id presence in `/api/session/active` `data` (dict keys, list of ids or `{id}` dicts); any other shape reads as idle, which the server's real shape may not match. Pinned by `test_oc_active_shapes`, not confirmed against every server version.
  - A missing `OPENCODE_PASSWORD` against a secured server sends no `Authorization` header and prints a bare 401; it could name the variable.
  - `GET /message` errors in the new idle check are swallowed with the other hiccups, so a server that never serves `/message` polls until `--timeout` (124) instead of saying why.

- 2027-01-01 · `install.sh agent-usage` on Git-bash exits silently (RC=0, nothing installed) because `flock` is missing on Windows. Found while installing the `--check <model>` change: deployed by hand with `install -m 755 bin/agent-usage ~/.local/bin/agent-usage` + `--self-test`, same steps install.sh runs. Fix: use install.sh's own copy path when flock is unavailable, or skip the lock on non-Linux. Linux/VPS unaffected.

- 2026-12-09 · Verify rescue delivery, narrow quota detection, bound hook overhead and report missing lineage. The [workflow review](WORKFLOW-REVIEW.md#findings-still-open) records affected paths and acceptance cases.

- 2026-12-09 · After a week on Codex Pro $100: compare weekly usage on a similar mix of
  GPT-5.6 Luna coordination with routed implementation. Count advisor consults, handoffs, failed checks and rework. Also compare the Claude limit
  warnings against the advisor change (see the advisor item below). From the Pro upgrade.

- 2026-12-09 · A partial `install.sh <part>` on a host without an install record writes a record
  of only that part, and `check.sh` then silently skips every unrecorded hook, proxy and
  Ponytail check. Found by the review of the advisor change.

- 2026-12-09 · Decide after a week whether the Opus advisor pays off: compare Claude limit
  warnings before/after and `/usage` advisor totals; if Opus threads spend much on advisor calls,
  find a way to attach it to Sonnet threads only. From the advisor reel research.
- 2026-12-09 · ChatGPT Pro $100 (no 5-hour limit, allowance unpublished, recently doubled) if
  Codex hits its weekly cap most weeks. From the subscription review.

- 2026-12-07 · Run the VPS guide on a newly provisioned OCI tenancy. This would verify
  the console steps, first-boot firewall defaults and remote pairing on a clean machine.
  Identified while reconstructing the setup from the existing server.
