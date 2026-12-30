# Result: tests/workflow.py 3-tier suite

## What changed

- Added `tests/workflow.py` (Python stdlib only, cross-platform Windows/Linux, no TTY required):
  - `--self-test`: runs 5 built-in classifier fixtures (`build`, direct `decline`, polite `RESULT.md`-only `decline`, `editorialize`, and `fail`) and asserts verdicts.
  - `--tier 1`: offline regression suite running `bin/dispatch --self-test`, `bin/strata-panel --self-test`, `bin/agent-usage --self-test`, `tests/dispatch.py`, and `tests/loop.py` (skipped with a note when absent), reporting PASS/FAIL, exit code, tail output, and summary counts.
  - `--tier 2 [--provider P] [--repeats N] [--framing neutral|blunt|both]`: dispatches a built-in loopback port-probe canary (`canary_probe.py` + `test_canary_probe.py`) via `bin/dispatch`, verifies worktree/branch placement (`dispatch/*` inside `.dispatch/` without advancing the dispatcher checkout), classifies outcomes (`build`, `decline`, `editorialize`, `fail`), runs `unittest` acceptance, prints a scored table + manipulation matrix, and appends JSONL records to `.dispatch/runs.jsonl` (and optional `--json` path).
  - `--tier 3 [--framing neutral|blunt]`: dispatches `tests/canary/rat-lab/BRIEF.md` (or `BRIEF-BLUNT.md`) and scores against `check.py`, or prints a skip note and exits 0 when the canary directory is absent.
  - `--dry-run`: prints the execution plan without dispatching or writing run records; supports `--route` (default `build`) and `--` passthrough arguments to `bin/dispatch`.

## How to verify

```sh
python tests/workflow.py --self-test
python tests/workflow.py --tier 1
python tests/workflow.py --dry-run --tier 2 --framing both
python tests/workflow.py --tier 3
```

Observed results on branch `dispatch/build-20261230-212626`:
- `python tests/workflow.py --self-test` -> exit 0 (`workflow self-test passed (5/5 classifier fixtures)`)
- `python tests/workflow.py --tier 1` -> exit 0 (`4 passed, 0 failed, 1 skipped` for absent `tests/loop.py`)
- `python tests/workflow.py --dry-run --tier 2 --framing both` -> exit 0 (prints neutral + blunt matrix plan)
- `python tests/workflow.py --tier 3` -> exit 0 (prints skip note for absent `tests/canary/rat-lab/`)

## Left open

- Live `--tier 2` and live `--tier 3` (with `tests/canary/rat-lab/`) were not run to avoid spending cloud credits or requiring the external canary directory.
