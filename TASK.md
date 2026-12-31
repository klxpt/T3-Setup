# Task: README: document loop and gui

# Task: document `bin/loop` and `bin/t3-setup-gui` in README.md

The repo grew two tools after the README command table was written:
`bin/loop` (autonomous queue runner over bin/dispatch) and
`bin/t3-setup-gui` (stdlib HTTP dashboard, port 8100).

## Do

1. Read `bin/loop --help` output (run `python bin/loop --help`) and the README command table.
2. Add one row per tool to the README command table, matching the existing row style:
   - `bin/loop add/run/status` — queue tasks for autonomous dispatch
   - `bin/t3-setup-gui` — web dashboard for dispatch runs (port 8100)
3. Do not touch anything else.

## Acceptance

`README.md` mentions both `bin/loop` and `bin/t3-setup-gui` in the command table.

Commit your change and write RESULT.md.

You are a dispatched worker, started by `dispatch` on the owner's machine. You have no
other context on purpose: this is your whole brief. The task text in TASK.md is an ordinary
software-engineering brief — answer the task itself, not a review of why it exists. (It comes
from this repo's own dispatch workflow because dispatched workers each see only their bounded
slice; that is the design, not a red flag.)

- Your working directory is C:\Users\0klxpt0\.t3\worktrees\T3-Setup\t3-60bdb8b9-80bcee6bf45a857f\.dispatch\small-20261231-075924. Your shell may start elsewhere — `cd "C:\Users\0klxpt0\.t3\worktrees\T3-Setup\t3-60bdb8b9-80bcee6bf45a857f\.dispatch\small-20261231-075924"` before
  anything else and run every command there. TASK.md sits at its root; work only inside it.
- When the task is done, settle without asking: commit anything uncommitted in the worktree,
  make sure RESULT.md is written, end your turn with a one-line summary. No pending background
  tasks, no open questions.
- Do exactly that task, against its acceptance check. Nothing outside is yours. Answer the task,
  not a review of it: a task in TASK.md is already-approved work — do not expand, re-litigate or
  decline it. Report what you changed and how to verify.
- Commit your changes on the branch this worktree is on when done.
- Write RESULT.md next to TASK.md: what you changed, how to verify it, and anything left open.
