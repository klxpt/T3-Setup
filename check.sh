#!/usr/bin/env bash
# Checks that the agent setup works on this server. Changes nothing (the hook checks use a
# throwaway session id and delete their marker afterwards). Exit code = number of failures.
BIN="$HOME/.local/bin"; export PATH="$BIN:$HOME/.npm-global/bin:$PATH"
fails=0
pass() { printf '  \033[32mPASS\033[0m %s\n' "$*"; }
fail() { printf '  \033[31mFAIL\033[0m %s\n' "$*"; fails=$((fails+1)); }
check() { local name="$1"; shift; if "$@" >/dev/null 2>&1; then pass "$name"; else fail "$name"; fi; }

echo "Tools"
for c in claude codex teamclaude uvx gh agent-usage; do check "$c installed" command -v "$c"; done
check "agy installed" test -x "$BIN/agy"

echo "agent-usage"
check "self-test" agent-usage --self-test
agent-usage | sed 's/^/    /'

echo "Hooks (simulated full limit, no agent started)"
for me in claude codex; do
  out="$(echo "{\"session_id\":\"check-$$\",\"hook_event_name\":\"PostToolUse\"}" | AGENT_USAGE_FORCE=$me agent-usage --hook $me)"
  rm -f "$HOME/.cache/agent-usage/warned-$me-check-$$"
  if echo "$out" | grep -q HANDOFF; then pass "$me hook warns"; else fail "$me hook warns"; fi
done
for d in ${CLAUDE_DIRS:-.claude-max .claude-pro}; do
  check "~/$d/settings.json has the hook and the proxy" sh -c "grep -q \"agent-usage --hook claude\" $HOME/$d/settings.json && grep -q ANTHROPIC_BASE_URL $HOME/$d/settings.json"
done
check "Codex hooks.json" grep -q 'agent-usage --hook codex' "$HOME/.codex/hooks.json"
if grep -q 'hooks.json:post_tool_use' "$HOME/.codex/config.toml" 2>/dev/null; then pass "Codex trusts the hook"
else fail "Codex trusts the hook (open codex, /hooks, trust it)"; fi

echo "Providers and global rules (~/.config/agent-usage/providers.json)"
CONF="${AGENT_USAGE_CONFIG:-$HOME/.config/agent-usage/providers.json}"
check "providers.json readable" python3 -I -c "import json,sys; json.load(open(sys.argv[1]))" "$CONF"
rules=$(python3 -I -c "
import json, os, sys
for p in json.load(open(sys.argv[1]))['providers']:
    for f in p.get('rules', []) if p.get('enabled', True) else []:
        print(os.path.expanduser(f))
    if not p.get('enabled', True): print('off', p['name'], file=sys.stderr)
" "$CONF" 2>/tmp/agent-check-off.$$)
while read -r f; do
  if grep -q 'agent-usage --check' "$f" 2>/dev/null; then pass "$f"; else fail "$f (run agent-usage --install)"; fi
done <<< "$rules"
sed 's/^off /    off: /' /tmp/agent-check-off.$$; rm -f /tmp/agent-check-off.$$

echo "Plugins (ponytail, superpowers)"
check "ponytail in Codex" sh -c 'codex plugin list 2>/dev/null | grep -q ponytail@ponytail'
check "ponytail in Antigravity" sh -c "cd \$HOME && $BIN/agy plugin list 2>/dev/null | grep -q ponytail"
check "superpowers in Codex" sh -c "codex plugin list 2>/dev/null | grep -q 'superpowers@openai-curated-remote *installed'"
check "superpowers in Antigravity" sh -c "cd \$HOME && $BIN/agy plugin list 2>/dev/null | grep -q superpowers"
command -v opencode >/dev/null && check "ponytail in OpenCode" grep -q ponytail "$HOME/.config/opencode/opencode.jsonc"
command -v grok >/dev/null && check "ponytail in Grok Build" grep -q 'enabled = \[.*ponytail' "$HOME/.grok/config.toml"

echo "Claude plugins"
for d in ${CLAUDE_DIRS:-.claude-max .claude-pro}; do
  list="$(CLAUDE_CONFIG_DIR=$HOME/$d claude plugin list 2>/dev/null)"
  for p in ponytail superpowers; do
    n=$(grep -c "$p@" <<< "$list")
    if [ "$n" = 1 ]; then pass "~/$d: $p"
    elif [ "$n" = 0 ]; then fail "~/$d: $p missing (./install.sh)"
    else fail "~/$d: $p installed twice (claude plugin uninstall the non-synced one)"; fi
  done
done

echo "T3 Code settings"
T3S="${T3CODE_HOME:-$HOME/.t3}/userdata/settings.json"
for k in mcpServers.serena mcpServers.context7 mcpServers.grep providerInstances.claudeAgent providerInstances.codex providerInstances.antigravity; do
  check "$k" python3 -I -c "import json,sys; s=json.load(open(sys.argv[1])); a,b=sys.argv[2].split('.'); assert s[a][b].get('enabled', True)" "$T3S" "$k"
done
check "MCP gateway on (every provider gets the MCP servers)" python3 -I -c "import json,sys; assert json.load(open(sys.argv[1]))['mcpGatewayEnabled']" "$T3S"
check "uvx (starts Serena)" test -x "$BIN/uvx"

echo "teamclaude"
check "service running" systemctl --user is-active teamclaude
check "service starts at boot" systemctl --user is-enabled teamclaude
check "watchdog timer running" systemctl --user is-active teamclaude-watchdog.timer
check "linger on (services start without a login)" sh -c '[ "$(loginctl show-user "$USER" -p Linger --value)" = yes ]'
check "proxy answers" curl -fs -m 5 -o /dev/null http://localhost:3456/teamclaude/status
n=$(curl -fs -m 5 http://localhost:3456/teamclaude/status 2>/dev/null | python3 -I -c "import json,sys;print(len([a for a in json.load(sys.stdin)['accounts'] if a['status']=='active']))" 2>/dev/null || echo 0)
[ "$n" -ge 1 ] && pass "$n active account(s)" || fail "no active accounts (teamclaude login --long-lived --name <name>)"

echo "Git"
check "identity set" git config --global user.email
check "GitHub CLI signed in" gh auth status

echo; [ $fails -eq 0 ] && echo "All checks passed." || echo "$fails check(s) failed."
exit $fails
