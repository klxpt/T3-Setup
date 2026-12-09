# Backlog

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
