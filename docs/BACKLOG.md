# Backlog

- 2027-01-02 · **Pending delta re-review: watchdog hardening** (`c79cf05^1..4f3e79b`, the PR #1 range: tmp cleaner + memory watchdog hardening by Claude Opus 5.5 (`c79cf05`, `7f92153`) and GPT-5.6 Luna (`9fbdd7f`, `4f3e79b`)). The strong review route (`--route review --skip claudeAgent,codex --not claude,gpt`) printed "no provider left" (claude + gpt authored every code commit; retested 2027-01-02), so no reviewer was self-started. Quality backfill, not a gate — the hardening is installed and running. Retry the route when a provider slot frees; findings go to a follow-up fix.

- 2027-01-02 · **Pending delta re-review r3** of `a0515f1..1da19e3` (the r2-fix round: intervening-user idle carry, reserve occupied-by-marker, UTF-8 RESULT.md freshness). The strong review route (`--route review --skip claudeAgent,opencode,opencode-free,antigravity,codex --not claude,gemini,gpt`) printed "no provider left" — all four providers authored in the closeout range — so no reviewer was self-started; retested post-merge (after PR #12 landed as `6713208`), still exhausted. The merge is done, so this is now a quality backfill, not a merge gate: run the route from `Documents/Coding/T3-Setup` (Git Bash) when a provider slot frees or the owner approves a judgment `--skip`; findings go to a follow-up fix. Found during the closeout.

- 2027-01-02 · Accepted limits from the closeout review rounds (deliberately left, each small): (1) an empty-prompt ack from the opencode server makes the run time out 124 instead of failing fast (fail-safe, but slow to notice); (2) byte-identical RESULT.md recreation between probes false-fails the freshness check (recreated file has a new mtime but identical content/hash); (3) no dedicated offline test for the e2e `.done` mtime check (`tests/e2e.py`) — only live-probe coverage; (4) the e2e opencode probe checks branch placement inline instead of reusing the `tests/workflow.py:404` helper. All from the Sol review rounds; fix opportunistically with the next e2e change.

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
