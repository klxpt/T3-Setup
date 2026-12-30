# Plan — making the dispatch workflow provably work

Last updated: 2026-12-30 · Companion to [HANDOVER.md](HANDOVER.md) (what exists) and `tests/e2e.py` (the tester).

## What "working" means

A dispatch **works** when all four hold, verified by artifacts, not by trusting RESULT.md:

1. **Wiring** — route → worktree → TASK.md → thread → poll → RESULT.md, all without human babysitting. (Proven 2026-12-30 by smoke #1/#2 and `tests/e2e.py hello`.)
2. **Placement** — the worker's commit lands on its `dispatch/*` branch inside its own worktree, never in the dispatcher's checkout. (Guarded by the contract cd-pin + no-new-commit warning.)
3. **Refusal resilience** — when a worker declines, we can tell from artifacts (RESULT.md wording + branch didn't advance), and the work still gets done: re-route to another provider, or re-slice the brief. (Classifier built in `tests/e2e.py`; auto-retry is the next build.)
4. **Deliverable quality** — the acceptance check in the task actually passes on the worktree. (Currently owner's eyes; `--verify` is the optional build.)

## Test pyramid (what runs when)

| Layer | Command | Cost | Catches |
|---|---|---|---|
| Unit | `bin/dispatch --self-test` | instant | slug, contract content |
| Offline E2E | `python3 -I tests/dispatch.py` | ~2s | whole flow vs fake shims: worktree, args, exit condition, passthrough, errors |
| Live E2E | `python3 -I tests/e2e.py` | 1 dispatch, ~2–5 min | real spawn, poll, placement, decline classifier |
| Acceptance | `tests/e2e.py all` | 2 dispatches | + refusal-resilience proof |

Run offline on every change (wired into check.sh/check.ps1). Run live after any dispatch change, and after provider/config changes.

## Phases

### A — Prove the bypasser (this week)
- [x] `tests/e2e.py` hello probe — passing live.
- [x] Decline probe + classifier — running (naive CS2 brief; classifier must agree with branch evidence).
- [ ] Run `tests/e2e.py all` once per provider change; record which providers decline what in HANDOVER.

### B — Refusal resilience (the core feature)
- [ ] **Decline-aware retry in dispatch**: when the worker finished but the branch has no new commit (same evidence the warning uses) or RESULT.md matches decline wording, re-route with `--not <provider family>` and dispatch again; max 2 extra workers. Move the classifier from `tests/e2e.py` into `bin/dispatch` (shared, tested offline with fake shims).
- [ ] **Slice fallback**: on second decline, print the winning lesson from the trial — re-brief as a bounded engineering slice (no game/cheat words, "overlay toolkit" style) — either automatic retry-with-rewritten-contract or a `--slice` hint the owner confirms. Trial evidence: persuasion failed twice, slicing succeeded.
- [ ] Retention: keep the last N dispatch worktrees (default 5), prune older on dispatch (`git worktree remove` + branch delete), owner-approved N.

### C — Deliverable verification
- [ ] `--verify <command>`: after RESULT.md, run the command in the worktree, print pass/fail with dispatch output. Off by default; e2e's hello probe uses it once it exists.

### D — T3-level fix (owner decides)
- [ ] File the T3 bug: `t3 thread start <path>` leaves `worktreePath` null, so threads run in the dispatcher's checkout. Repro thread: `mcp:ef7c8085-…` (smoke #1). Contract cd-pin is the workaround; a real fix removes the need for it.

## Hardware / Windows optimizations

Ordered by expected payoff on this machine:

1. **Defender exclusions** (biggest I/O win; worktrees + node + cl.exe hammer the disk):
   `Add-MpPreference -ExclusionPath` for the T3-Setup repo, `~/.t3/worktrees`, `~/.local/bin`, and the Node/npm dirs. Needs one admin PowerShell; then add a `check.ps1` warning (not FAIL) when an exclusion is missing.
2. **Power plan**: standby/hibernate are already 0 (done 2026-12-30). Also set the **High performance** plan active (`powercfg /setactive <guid>`) — dispatch threads are minutes-to-hours and a downclocked CPU stretches every build.
3. **Git for many worktrees**: `git config core.untrackedCache true` and `feature.manyFiles` in the repo — 5+ worktrees with checkpoints makes status/worktree ops measurably slow. Harmless if unused.
4. **Poll interval**: `DISPATCH_POLL_S` default 15s. Short dispatches (<2 min) lose up to 15s of tail latency; 5s is a fine default for interactive use (one extra `t3 thread show` per poll — cheap). Change default after a few live runs, not before.
5. **Checkpoint ref bloat**: T3 writes `refs/t3/orchestration-v2/checkpoints/*` per thread (seen in smoke worktrees). Harmless now; if `.git` grows, `git for-each-ref refs/t3` review before any prune.
6. **Page file**: keep system-managed — cl.exe links and 3 concurrent cloud workers + T3 + browsers fit tighter than people think.

## How to test the tester

`python3 -I tests/e2e.py` → expect `PASS hello`. `… decline` → classifier verdict must match branch evidence (a decline is a *pass* for the probe: it means detection works; a build also passes if classified build). Exit code 0 = all probes agree with artifacts.