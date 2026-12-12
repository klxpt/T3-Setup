# Codex Cloud coordination feasibility

Status: investigated 2026-12-12; no cloud task was submitted.

## Result

The supported OpenAI path exists, but it is not currently callable through this T3-Setup
integration surface. OpenAI's Agents API is a separate, API-key-authenticated product surface for
managed Codex sessions. It can provision an OpenAI-hosted sandbox, retain a session, accept later
input, stream or webhook progress, and produce artifacts. It is billed at API and sandbox rates.
Codex Cloud in ChatGPT is a product workflow requiring ChatGPT sign-in; the local CLI's API-key
authentication does not itself enable ChatGPT Codex Cloud.

T3's callable orchestration surface is different: it exposes app-owned T3 threads and provider
sessions. The capability probe on this branch reported `appOwnedSubagents`, async polling,
thread management, cancellation and batch creation, and the available providers include Codex,
Claude, Antigravity and OpenCode. That proves T3 can create, monitor, steer and cancel T3-managed
child threads, not that it can create or control OpenAI-hosted Agents API sessions.

| Requested capability | Proven here | Limitation |
|---|---|---|
| Create worker | T3 child-thread creation; Agents API session creation in official docs | No T3 tool bridges to Agents API |
| Status/progress | T3 async polling; Agents API stream/webhook docs | No hosted-session ID or event adapter in T3 |
| Deliver a question / same task | T3 thread send; Agents API continue/steer docs | No supported relay from T3 to a hosted session |
| Cancel | T3 capability metadata reports cancellation | Agents API cancellation endpoint was not verified; no T3-to-Agents control |
| Retrieve diffs/tests/PRs | T3 workers can report through their thread; Codex Cloud product supports review/follow-up/PR workflow | No hosted artifact/result collector in this repository |

## Safe conclusion

Do not add an SDK, hidden endpoint, session-reuse trick, arbitrary host command, or automatic
credential forwarding. A private-repo handoff would still require an owner-approved hosted task
and a supported GitHub/Codex Cloud connection, so it is not a coordinator integration.

The smallest viable future change is an explicitly opt-in adapter around the official Agents API,
using a separately supplied API key and a deliberately scoped OpenAI-hosted environment. It would
need a documented session lifecycle, allowlisted project context/MCP tools, owner approval before
creation, bounded capacity checks, explicit question escalation, and artifact/PR retrieval. This
session did not implement it because T3 has no supported callable API bridge and the owner forbade
new credentials and real submissions.

## Evidence and test boundary

- Official OpenAI Agents API docs were checked for session creation, managed environments, input,
  progress events, continuation/steering, subagents, artifacts and deletion.
- Official Codex Cloud docs were checked for per-task workspaces, follow-up, review and PR flow.
- Official authentication docs distinguish ChatGPT-required Codex Cloud from API-key local work.
- T3 `orchestrator_capabilities` was called once; no real cloud submission, account change,
  external message, credential access, load test or local cloud emulation was performed.
- Cancellation, artifact retrieval and PR creation were not exercised against a hosted session.

Sources: [Agents API](https://developers.openai.com/api/docs/guides/agents-api/overview),
[Codex Cloud](https://learn.chatgpt.com/docs/cloud),
[Authentication](https://learn.chatgpt.com/docs/auth).
