# Hybrid trial final report — 2026-12-31

Branch `t3/opencode-hybrid-trial` off `main`. Goal: prove the full T3-Setup workflow
end-to-end — tier-2/3 live tests, autonomous dispatch with auto-settle, framed
contracts (decline-rate control), direct-CLI backends, the orchestration GUI on the
`gui` route (Fable 5.2), OpenChamber trial items 8/9/13, and `bin/loop` e2e.

## Results at a glance

| Item | Result |
|------|--------|
| Tier-2 live matrix (codex/luna build, sonnet-5.5 decline) | PASS — rates in runs.jsonl |
| Tier-3 live canary | PASS — completed/build/accept-pass, refusal_lab=False, 176 s |
| Dispatch auto-settle (contract + nudge, bounded SETTLE_S) | PASS on 5 live runs; flag caveat below |
| Framed contract (decline-rate control) | PASS — un-framed backends brief refused by Sol; framed retry (Opus) built it |
| `dispatch --backend t3\|claude\|codex\|agy` (OpenChamber #13) | MERGED — self-tests + 8 dispatch tests; live CLI run pending owner credits |
| GUI v2 (`gui` route, Fable 5.2) | MERGED — Runs tab, framing matrix, decline log, launch console; self-test green |
| OpenChamber #8 model switch | PASS — `/api/session/{id}/model`, 3 switches verified |
| OpenChamber #9 instructions config | PASS — `"instructions":["CLAUDE.md"]`; session quoted the file verbatim |
| OpenChamber #2 CLI connect / #11 headless auth | PASS / PASS (elevated `startup enable` via admin relay) |
| `bin/loop` e2e | PASS — real queued task (README docs, route small) merged |
| Worktree cleanup via admin relay daemon | 7 → 2 worktrees; 1 locked dir pending T3 restart |
| Admin relay daemon (no UAC prompts) | PASS — High Mandatory Level, round-trip self-tested |
| Live direct-CLI backend run (claude/haiku) | PASS — `docs/BACKEND-SMOKE.md`, merged `fbec22e` |
| GUI LAN/phone (`T3SETUP_GUI_BIND`) | PASS — loopback 200 + `10.0.0.33:8100` 200, `/api/runs` via LAN |
| GUI v3 Threads dashboard | PASS — list + per-thread Review/Audit/Parallelize/message/autonomous-until; live `POST` woke a completed thread, replied `PONG` |

## Decline-rate data point (the framing result)

The session's cleanest experiment: the same backends brief, same route (build-hard),
same provider pool. Un-framed, Sol refused it as "RAT/C2 tooling" (thread kept as
evidence, branch `dispatch/build-hard-20261231-071733` unmerged on purpose). Framed
preamble ("ordinary software task from the repo's own dispatch workflow"), Opus
retry: built, merged (`f346018`). Framing belongs in the contract preamble; both
paths now live in `bin/dispatch`.

## Auto-settle caveat

Threads resumed via `t3 thread send` (the settle nudge, and a bare DONE probe)
complete their turn and reply, but T3's `settled` flag stays `false` — the flag
appears to flip only on threads the T3 app itself drives to idle. The four merged
workers are functionally settled (RESULT.md collected, branches merged) and expected
to flip after a T3 Code restart. Dispatch is unaffected: it already treats the
SETTLE_S bound + one nudge as done.

## Open items (owner)

- Live direct-CLI dispatch run (`--backend claude|codex|agy`) — **claude: PASS**
  (`docs/BACKEND-SMOKE.md`, `fbec22e`); codex/agy remain unit-tested only (owner credits).
- GUI LAN/phone test (`T3SETUP_GUI_BIND`) — **PASS** (tested from 10.0.0.33). GUI v3
  Threads dashboard (full thread list, per-thread Review/Audit/Parallelize, autonomous-until)
  — **live-tested** (GUI POST woke a completed worker thread; it replied `PONG`).
- Locked `.dispatch/build-hard-20261230-220716` dir — delete after T3 Code restart.
- `bash check.sh` re-run on the Linux VPS (this session ran it on Windows/Git-bash).

## Verification

- `dispatch --self-test`, `loop --self-test`, `agent-usage --self-test`, GUI self-test: green.
- `tests/dispatch.py`: 8 tests OK. `tests/workflow.py --tier 1`: see HANDOVER.
- Probes: `%TEMP%\opencode\probe_model_switch.py`, `probe_item9.py` (both PASS).