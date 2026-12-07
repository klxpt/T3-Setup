Added global concise-reply rule ("Replies to the owner": needs-you steps first, short summary, heads-up) to `bin/agent-usage` and installed across all providers.
Quota handoffs now switch the same T3 Code thread in place via an async `delegate_task` (`t3_thread_wait` → `t3_thread_configure` → `t3_thread_send` with `freshContext: true`), falling back to `t3_thread_launch` only if `delegate_task` is unavailable (removed `(Current)`/`(Handoff)` title prefixes).
Fixed Codex 5h vs 7d reset selection after usage_limit_exceeded and deduped parallel PostToolUse hooks with flock.
