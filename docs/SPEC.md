# T3-Setup specification

Version 8 · 2026-12-10

T3-Setup rebuilds the owner’s T3 Code environment on a Linux development account.
[README](../README.md) defines the tooling and quota handoff behavior. The [VPS
guide](VPS-SETUP.md) covers an OCI Ubuntu ARM host, command-by-command installation
and per-provider authentication.

- T3 Code, TeamClaude, each Claude profile, Codex, Antigravity, OpenCode, Grok Build,
  the MCP bundle, Ponytail and agent-usage can be selected independently. Selecting
  companions together wires up their integrations. Grok Build is opt-in and disabled in
  the T3 settings template.
- On Linux, T3 Code owns its runtime and user service. TeamClaude runs as a user service
  with a watchdog. Services can start before login when linger is enabled.
  `user.slice` runs at CPUWeight=10, so system services and Docker sites win CPU over agents. T3 Connect
  provides remote access without a public application listener.
- The installer adds templates and missing settings. Existing configuration and
  credentials belong to the development account. Reauthenticate on a fresh machine.
- The checker verifies the installed binaries, services, selected integrations and
  agent-usage checks. Check end-to-end account access by opening a T3 thread after login.
- T3-Setup can pilot opt-in cleanup in a private Linux scratch directory created for one
  task. Track disposables in a separate manifest, dry-run by default, and apply only after
  success with explicit approval on the command line. Worktrees and shared artifacts stay
  outside task cleanup.
- Prefer Claude Code Sonnet 5.5 medium with its built-in Opus advisor for new main threads.
  The first eligible fallback is Codex GPT-5.6 Luna at low effort and Standard speed. Route scoped work and advice to suitable worker models. The prompt can
  request a different main-thread model. Automatic main and helper routes exclude GPT-6 Luna.
- Ordinary workers use the routine build tiers. Reserve Neon for hard builds or advice, Sol for
  advice and specialist work, and Astra for explicitly exceptional builds. Regular Gemini
  handoffs use Hydrogen medium.
- Review each integrated implementation with a different provider and model family from
  every author. Record the reviewed revision so the PR can reuse it. If the independent
  route is empty, the review remains pending.
- An available Pi instance can handle public or synthetic small helper tasks on a pinned
  free OpenRouter model. This route falls back to the standard small-task route.
- A Sonnet 5.5 main thread implements and tests a small, single-outcome fix directly when both steps share context. Include its provider and family among the authors excluded from final review. Other main models, including GPT-5.6 Luna, delegate implementation unless the owner explicitly requests inline coding.
- Every coordinator delegates independent milestone outcomes in parallel and sequences dependent work. Each worker owns one outcome and its corrections. A cheap nested helper is appropriate for separable work off the critical path or when stronger-model allowance is worth the added latency.
- Report delegation frequency and observed outcomes on demand from existing T3 metadata. The
  report supports local aggregate snapshots and adds no work to agent turns.
- `bin/dispatch` sends one bounded task to a routed cloud worker as an isolated T3 thread:
  a throwaway git worktree (`.dispatch/<task>`, branch `dispatch/<task>`), a `TASK.md` the
  worker reads as its whole brief, and a `RESULT.md` it writes back. The worker sees only its
  slice, so the owner's constraints on the main thread never reach it. Installed with the
  agent-usage component; `dispatch --self-test` and `check.sh` cover it.
