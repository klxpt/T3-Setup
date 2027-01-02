#!/usr/bin/env bash
# Verify installed components. Provider logins are checked separately in the VPS guide.
set -u
BIN="$HOME/.local/bin"
CFG="${XDG_CONFIG_HOME:-$HOME/.config}"
CODEX="${CODEX_HOME:-$HOME/.codex}"
T3S="${T3CODE_HOME:-$HOME/.t3}/userdata/settings.json"
export PATH="$BIN:$HOME/.npm-global/bin:$HOME/.opencode/bin:$HOME/.grok/bin:$PATH"

fails=0
pass() { printf '  \033[32mPASS\033[0m %s\n' "$*"; }
fail() { printf '  \033[31mFAIL\033[0m %s\n' "$*"; fails=$((fails+1)); }
skip() { printf '  SKIP %s\n' "$*"; }
check() { local name="$1"; shift; if "$@" >/dev/null 2>&1; then pass "$name"; else fail "$name"; fi; }
have() { command -v "$1" >/dev/null 2>&1; }

record="$CFG/t3-setup/components"
recorded() { grep -Fxq "$1" "$record" 2>/dev/null; }
installed() { recorded "$1" || have "${2:-$1}"; }
integration() { [ ! -f "$record" ] || recorded "$1"; }
t3_setting() {
  python3 -I -c '
import json, sys
settings = json.load(open(sys.argv[1]))
for field in sys.argv[2].split("."):
    settings = settings[field]
assert settings.get("enabled", True) if isinstance(settings, dict) else settings
' "$T3S" "$1"
}
active_provider() {
  python3 -I -c '
import json, sys
assert any(p["name"] == sys.argv[2] and p.get("enabled", True) for p in json.load(open(sys.argv[1]))["providers"])
' "$CONF" "$1"
}

echo "Tools"
for c in t3code codex antigravity opencode grok teamclaude serena agent-usage; do
  case "$c" in
    t3code) bin=t3 ;;
    antigravity) bin=agy ;;
    serena) bin=uvx ;;
    *) bin="$c" ;;
  esac
  if installed "$c" "$bin"; then check "$bin installed" have "$bin"; else skip "$c"; fi
done

usage=0
if installed agent-usage; then
  usage=1
  CONF="${AGENT_USAGE_CONFIG:-$HOME/.config/agent-usage/providers.json}"
  echo "agent-usage"
  check "self-test" agent-usage --self-test
  check "dispatch self-test" python3 -I "$(dirname "$0")/bin/dispatch" --self-test
  check "dispatch tests" python3 -I "$(dirname "$0")/tests/dispatch.py"
  check "workflow stats installed" agent-workflow-stats --help
  if rules=$(python3 -I - "$CONF" <<'PY'
import json, os, sys
for p in json.load(open(sys.argv[1]))["providers"]:
    if p.get("enabled", True):
        for path in p.get("rules", []):
            print(os.path.expanduser(path))
PY
  ); then
    pass "provider config readable"
    while IFS= read -r rule; do
      if [ -n "$rule" ]; then check "$rule" grep -q 'agent-usage --check' "$rule"; fi
    done <<< "$rules"
  else
    fail "provider config readable"
  fi
  # The hook can't recommend a provider if the installation has no alternative.
  count=$(python3 -I -c '
import json, sys
print(sum(p.get("enabled", True) for p in json.load(open(sys.argv[1]))["providers"]))
' "$CONF" 2>/dev/null) || count=0
  for me in claude codex; do
    if [ "$count" -lt 2 ] || ! active_provider "$me" >/dev/null 2>&1; then continue; fi
    out="$(printf '{"session_id":"check-%s","hook_event_name":"PostToolUse"}\n' "$$" | AGENT_USAGE_FORCE="$me" agent-usage --hook "$me")"
    rm -f "$HOME/.cache/agent-usage/warned-$me-check-$$"
    check "$me hook warns" grep -q HANDOFF <<< "$out"
  done
  agent-usage | sed 's/^/    /'
fi

for dir in .claude .claude-max .claude-pro; do
  part="${dir#.}"
  if [ "$part" = claude ]; then part=claude-default; fi
  if ! recorded "$part" && [ ! -f "$HOME/$dir/settings.json" ]; then continue; fi
  check "~/$dir Claude CLI" have claude
  settings="$HOME/$dir/settings.json"
  check "~/$dir settings" python3 -I -m json.tool "$settings"
  if integration "explore-$dir"; then
    check "~/$dir Opus advisor" grep -q '"advisorModel": "opus"' "$settings"
    check "~/$dir Explore on Haiku" grep -q '^model: haiku' "$HOME/$dir/agents/Explore.md"
  fi
  if [ "$part" != claude-default ]; then
    if [ "$usage" = 1 ] && integration "hook-$dir"; then
      check "~/$dir handoff hook" grep -q 'agent-usage --hook claude' "$settings"
    fi
    if installed teamclaude && integration "proxy-$dir"; then
      check "~/$dir proxy setting" grep -q ANTHROPIC_BASE_URL "$settings"
    fi
  fi
  if integration "ponytail-$part"; then
    list="$(CLAUDE_CONFIG_DIR="$HOME/$dir" claude plugin list </dev/null 2>/dev/null)"
    # Claude prints a "ponytail@synced ... not loaded" conflict warning that also
    # contains ponytail@; count plugin lines, not warning text.
    check "~/$dir Ponytail installed once" test "$(grep 'ponytail@' <<< "$list" | grep -vc 'not loaded')" = 1
    if [ "$part" = claude-max ]; then
      check "~/$dir status line setting" grep -q ponytail-statusline.sh "$settings"
      check "~/$dir status line script" test -r "$HOME/$dir/ponytail-statusline.sh"
    fi
  fi
done

if installed codex; then
  check "Codex model, effort and speed configured" python3 -I "$(dirname "$0")/config/setup.py" codex-defaults probe
  if [ "$usage" = 1 ] && integration hook-codex; then
    check "Codex handoff hook" grep -q 'agent-usage --hook codex' "$CODEX/hooks.json"
    if grep -q 'hooks.json:post_tool_use' "$CODEX/config.toml" 2>/dev/null || [ -d "$CODEX/.hook-trust" ]; then
      pass "Codex hook trust store exists"
    else
      fail "Codex hook trust (open codex, /hooks, trust the agent-usage hook)"
    fi
  fi
  if integration ponytail-codex; then
    check "Ponytail in Codex" bash -c 'codex plugin list </dev/null 2>/dev/null | grep -q ponytail@ponytail'
  fi
fi
if installed antigravity agy && integration ponytail-antigravity; then
  check "Ponytail in Antigravity" bash -c 'cd "$HOME" && agy plugin list </dev/null 2>/dev/null | grep -q "ponytail (enabled"'
fi
if installed agent-usage && installed t3code t3; then
  check "limit watchdog timer running" systemctl --user is-active agent-usage-watchdog.timer
fi
if installed agent-usage; then
  check "memory watchdog installed" test -x "$BIN/mem-watchdog"
  check "tmp cleaner timer running" systemctl --user is-active t3-tmp-clean.timer
  check "memory watchdog timer running" systemctl --user is-active mem-watchdog.timer
fi
if installed codex; then
  check "superpowers off in Codex" grep -Fq '[plugins."superpowers@openai-curated-remote"]' "${CODEX_HOME:-$HOME/.codex}/config.toml"
fi
if installed opencode; then
  check "OpenCode 2.0.18 or later (T3 Code needs it)" bash -c 'printf "%s\n%s\n" 2.0.18 "$(opencode --version | grep -oE "[0-9]+(\.[0-9]+)+")" | sort -VC'
fi
if installed teamclaude; then
  check "claude alias through teamclaude" grep -Fq "alias claude='teamclaude run --'" "$HOME/.bashrc"
fi
if installed opencode && integration ponytail-opencode; then
  check "Ponytail in OpenCode" grep -q '@dietrichgebert/ponytail' "$CFG/opencode/opencode.json" "$CFG/opencode/opencode.jsonc"
fi
if installed grok && integration ponytail-grok; then
  check "Ponytail in Grok Build" grep -q ponytail "$HOME/.grok/config.toml"
fi

if installed t3code t3; then
  echo "T3 Code"
  check "service running" systemctl --user is-active t3code
  check "service starts at boot" systemctl --user is-enabled t3code
  check "settings readable" python3 -I -m json.tool "$T3S"
  if recorded t3code; then
    check "service provider PATH" test -f "$CFG/systemd/user/t3code.service.d/10-t3-setup-path.conf"
  fi
  for provider in claudeAgent:claude-max:claude claude_pro:claude-pro:claude codex:codex:codex antigravity:antigravity:agy opencode:opencode:opencode; do
    IFS=: read -r instance part bin <<< "$provider"
    if recorded "t3-$part" || { [ ! -f "$record" ] && have "$bin" && { [ "$bin" != claude ] || [ -f "$HOME/.$part/settings.json" ]; }; }; then
      check "T3 provider $instance" t3_setting "providerInstances.$instance"
    fi
  done
  if recorded t3-grok; then check "T3 Grok provider" t3_setting providerInstances.cursor.driver; fi
  if installed serena uvx && integration t3-serena; then
    for server in serena context7 grep; do check "$server MCP" t3_setting "mcpServers.$server"; done
    check "MCP gateway" t3_setting mcpGatewayEnabled
  fi
fi

if installed teamclaude; then
  echo "TeamClaude"
  check "service running" systemctl --user is-active teamclaude
  check "service starts at boot" systemctl --user is-enabled teamclaude
  check "watchdog timer running" systemctl --user is-active teamclaude-watchdog.timer
  check "proxy answers" curl -fs -m 5 -o /dev/null http://localhost:3456/teamclaude/status
  accounts=$(curl -fs -m 5 http://localhost:3456/teamclaude/status 2>/dev/null | python3 -I -c '
import json, sys
print(sum(a["status"] == "active" for a in json.load(sys.stdin)["accounts"]))
' 2>/dev/null) || accounts=0
  if [ "$accounts" -ge 1 ]; then pass "$accounts active account(s)"
  else fail "no active TeamClaude accounts (run teamclaude login)"; fi
fi
if installed t3code t3 || installed teamclaude; then
  check "linger on (services start before login)" test "$(loginctl show-user "$(id -un)" -p Linger --value)" = yes
  check "agents yield CPU to live sites (user.slice CPUWeight=10)" test "$(systemctl show user.slice -p CPUWeight --value)" = 10
fi

if have git; then check "Git identity set" git config --global user.email; else skip "Git"; fi
if have gh && gh auth status >/dev/null 2>&1; then pass "GitHub CLI signed in"
else skip "GitHub CLI sign-in (optional)"; fi
echo
if [ "$fails" -eq 0 ]; then echo "All checks passed."; else echo "$fails check(s) failed."; fi
exit "$fails"
