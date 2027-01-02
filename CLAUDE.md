# T3-Setup

T3-Setup rebuilds the owner’s T3 Code environment on Linux. Keep Bash, standard-library
Python and systemd for setup.

## Before work

Read the [spec](docs/SPEC.md), [README](README.md) and [handover](docs/HANDOVER.md).
Edit generated global agent rules in `bin/agent-usage`.

## After work

Run `bash -n install.sh`, `bash -n check.sh`, `python3 -I tests/setup.py`,
`python3 -I tests/dispatch.py` and `bash check.sh`. After a dispatch change, also run the
live acceptance tester `python3 -I tests/e2e.py` (hello probe; `all` adds the decline probe).
Run `bin/agent-usage --self-test` before installing changes to agent-usage. Update the
handover and progress notes. Fix stale setup instructions in [the VPS guide](docs/VPS-SETUP.md).

Keep config changes additive. Store credentials, account identifiers and sessions only on
the target machine. Use the smallest complete change and call out any check that needs a fresh host.

## Delegation

Research and build work goes to cloud workers by default (`delegate_task` or `bin/dispatch`):
Claude/Codex/Gemini subscriptions do the heavy lifting; the local model orchestrates,
synthesizes and reviews. Native subagents only for tiny tasks or when cloud is unavailable.
`bin/dispatch --framing <name>` uses a built-in template (`build`, `review`, `advisor`, `canary`)
when the name matches; any other string is appended to TASK.md verbatim, as before.
