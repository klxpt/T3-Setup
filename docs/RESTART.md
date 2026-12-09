# Restart and resume

As the development account on the server:

```bash
cd ~/Projects/T3-Setup
bash check.sh
```

If T3 is installed, check `t3 connect status`. After active turns have finished, restart
with `t3 service restart` if needed. Read recent service output with
`journalctl --user -u t3code -n 50` and check `~/.t3/userdata/logs/boot-service.log`.
If TeamClaude is installed and unavailable, check `teamclaude status`, then use
`systemctl --user restart teamclaude` if needed. Its watchdog also restarts the proxy
after repeated failures. Linger keeps both services running across SSH sessions.

After updating the handoff script, run `agent-usage --install` to refresh the generated rules.
New main threads prefer Claude Code Sonnet 5.5 medium with its built-in Opus advisor. Codex GPT-5.6 Luna low at Standard speed is the first fallback. Existing threads keep their selected model until they switch.

For a new session, read [CLAUDE.md](../CLAUDE.md), the [spec](SPEC.md), [handover](HANDOVER.md),
and [progress](PROGRESS.md). Follow the [VPS guide](VPS-SETUP.md) when rebuilding elsewhere.
