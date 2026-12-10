# T3 workflow review · 9 December 2026

## What changed

The clearest mismatch was in the build dispatcher. A bounded fix on Codex could select Sol and a routine Gemini build could select Neon. The coordinator's own model setting had no effect on either pick. The screenshot's “GPT-6 Luna · 85%” matches the rotation diagram on main at 06e9756. The installed Codex fallback was already GPT-5.6 Luna low. The percentage is its handoff threshold.

| Decision | Operating rule |
|---|---|
| Who owns the job? | Sonnet medium with its built-in Opus advisor is the preferred coordinator. Luna 5.6 low is the first fallback. One worker owns one independently testable outcome and its focused tests. The coordinator owns integration and delivery. |
| When does a stronger model earn its cost? | Start ordinary work on the routine tier. A documented corruption risk spanning services, or a failing acceptance check that survives a corrected brief, justifies a hard worker. Select Astra explicitly for an exceptional build. A full routine pool alone gives no reason to escalate. |
| When does advice help? | Send one consequential question, the options and the relevant evidence. The worker keeps ownership and verifies the answer. Count Sonnet's native Opus consultation as that decision's consult. |
| When does nesting help? | A worker can hand off an independent fixture or investigation that will change its next decision. Keep short tasks with their owner. A fresh brief saves replaying the parent transcript, but each new agent still loads instructions and reads files. |
| Who reviews? | Run focused checks, integrate the code, then review the integrated revision once. Reserve an independent provider and family when allocating a multi-author change. Supply all code-author providers and families when routing the review. The router excludes sibling billing pools on the same driver. Record the SHA. An unchanged revision can carry its review into a PR. If an independent slot is unavailable, leave the review pending. |

The [routing table](MODEL-ROUTES.md#tasks) gives the concrete choices. Specialist spec, design and difficult debugging work have separate routes. Choosing a route is agent behavior. The router enforces the supplied provider and family exclusions when called. The coordinator still has to identify every author, judge whether the review is strong enough for the risk, and check that it covers the delivered commit.

## Findings still open

| Priority | Observed behavior and impact | Smallest useful correction and acceptance check |
|---|---|---|
| High | The watchdog marks a failed run handled when its rescue helper starts. A helper can exit before it resumes the target, leaving that run stranded. | Persist a pending rescue, confirm that the target advanced, and bound retries. Kill a fixture helper between launch and send, then verify the next scan recovers exactly once. |
| High | Quota detection searches the last assistant reply as well as the failure. A normal exception in a discussion about “429” can suppress an entire provider for an hour. | Use the provider error to mark quota exhaustion. Test a genuine limit and a TypeError accompanied by assistant prose about limits. |
| Medium | The default watchdog scan covers Git directories under one project glob. Other T3 project locations and linked worktrees can fall outside it. | Enumerate supported project roots or configure them explicitly. Exercise an ordinary checkout, an external T3 project and a linked worktree without rescuing the same thread twice. |
| Medium | Healthy post-tool hooks can reread usage on every command. This adds disk or network work while the agent is busy. | Cache successful checks briefly. Keep explicit checks fresh and the warning cooldown separate. Test two consecutive hooks and a subsequent explicit check. |
| Medium | Missing lineage can make delegation look absent. The report's token total covers observed, complete direct-child turns only. | Show unresolved records beside delegation rates. For a cost comparison, group comparable accepted changes and count root, descendant and advisor usage only where it can be attributed. Show missing coverage. |
| Low | Every fresh helper inherits a substantial global rulebook. Repeated policy descriptions can cost context and drift. | Consolidate duplicate routing prose around the executable table. Run the existing role and routing checks before removing text. Keep one copy of each decision rule. |

The checkout also tracks a generated Python bytecode file under `bin/__pycache__/`. Importing the script during a local probe can dirty the checkout. Removing that file from version control and ignoring bytecode would prevent accidental binary diffs.

## How to tell whether this saves anything

Use the existing on-demand report for comparable windows. Pair similar completed changes and record their acceptance checks, elapsed time, repeat attempts, and total observed input, cached input and output across available roles. Compare provider allowance separately from raw tokens. A lower unit price can still lose if the worker has to redo the job. The local snapshot during this review had complete turn coverage for 270 of 358 direct children (75.4%). Nested-helper frequency by itself cannot establish savings or code quality. This review adds no per-turn instrumentation.

## Matched installer trial · 10 December 2026

On the same installer bug, including one correction, Sonnet alone used 800,357 gross tokens in 102 seconds. Sonnet with a Haiku worker used 2,436,136 in 182 seconds. Estimated API list cost was about $0.294 solo and $0.266 with Haiku. Both candidates passed their own tests and failed independent compatibility checks. The experiment measured neither subscription allowance nor the cost of a release-ready fix.

This supports a narrow default for Sonnet on small, shared-context fixes. The trial did not measure parallel milestone work. Keep independent review for both paths and reuse the assigned worker for corrections.
