#!/usr/bin/env bash
# Sets up the agent environment on a fresh Linux server (Ubuntu/Debian, x86_64 or ARM64).
# Safe to run again: every step checks first and skips what is already done.
# Asks before each login and before anything that needs sudo. Never stores a secret in this repo.
#
#   ./install.sh            everything
#   ./install.sh --no-login skip the interactive logins (do them later, see README)
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
BIN="$HOME/.local/bin"
UNITS="$HOME/.config/systemd/user"
# One Claude config folder per Claude subscription; the first one gets the ponytail status line.
CLAUDE_DIRS=(${CLAUDE_DIRS:-.claude-max .claude-pro})
LOGIN=1; [ "${1:-}" = "--no-login" ] && LOGIN=0

say()  { printf '\n\033[1m== %s\033[0m\n' "$*"; }
ok()   { printf '   ✔ %s\n' "$*"; }
ask()  { [ -t 0 ] || return 1; read -r -p "   $* [y/N] " a; [ "$a" = y ] || [ "$a" = Y ]; }
have() { command -v "$1" >/dev/null 2>&1; }
mkdir -p "$BIN" "$UNITS"
export PATH="$BIN:$HOME/.npm-global/bin:$PATH"

say "1. Prerequisites"
for c in node npm python3 git curl; do have "$c" || { echo "   missing: $c (install it with apt first)"; exit 1; }; done
ok "node $(node -v), python3, git, curl"
# Global npm packages without sudo.
if [ ! -w "$(npm prefix -g)/lib" ] 2>/dev/null; then
  npm config set prefix "$HOME/.npm-global"
  grep -q npm-global "$HOME/.bashrc" 2>/dev/null || echo 'export PATH="$HOME/.local/bin:$HOME/.npm-global/bin:$PATH"' >> "$HOME/.bashrc"
  ok "npm installs global packages into ~/.npm-global"
fi

say "2. Command line tools"
for pkg in @anthropic-ai/claude-code @openai/codex @karpeleslab/teamclaude; do
  if npm ls -g --depth=0 "$pkg" >/dev/null 2>&1; then ok "$pkg already installed"; else npm install -g "$pkg"; ok "$pkg installed"; fi
done
tmp="$(mktemp -d)"
if [ ! -x "$BIN/agy" ]; then
  # Google's official Antigravity CLI installer (checks its download's SHA-512).
  curl -fsSL https://antigravity.google/cli/install.sh -o "$tmp/agy-install.sh" && bash "$tmp/agy-install.sh"
fi
ok "Antigravity CLI: $("$BIN/agy" --version 2>/dev/null || echo 'not installed')"
if ! have uvx; then
  # uv provides uvx, which T3 Code uses to start the Serena MCP server.
  curl -LsSf https://astral.sh/uv/install.sh -o "$tmp/uv-install.sh" && sh "$tmp/uv-install.sh"
fi
ok "uvx: $(command -v uvx || echo 'not found')"
rm -rf "$tmp"
have gh || echo "   GitHub CLI missing: sudo apt install gh (needed for pull requests from T3 Code)"

say "3. agent-usage and every agent's global rules"
install -m 755 "$HERE/bin/agent-usage" "$BIN/agent-usage"
# The provider list is yours to edit: copied once, never overwritten.
CONF="$HOME/.config/agent-usage/providers.json"
if [ -f "$CONF" ]; then ok "$CONF kept (compare with config/providers.json)"
else mkdir -p "$(dirname "$CONF")"; cp "$HERE/config/providers.json" "$CONF"; ok "$CONF"; fi
mkdir -p "${CLAUDE_DIRS[@]/#/$HOME/}"
"$BIN/agent-usage" --self-test
"$BIN/agent-usage" --install

say "4. Claude config folders: teamclaude proxy, handoff hook, status line"
first=1
install -m 755 "$HERE/config/ponytail-statusline.sh" "$HOME/${CLAUDE_DIRS[0]}/ponytail-statusline.sh"
for d in "${CLAUDE_DIRS[@]}"; do
  python3 -I - "$HOME/$d/settings.json" "$BIN/agent-usage" "$first" <<'EOF'
import json, os, sys
path, script, first = sys.argv[1], sys.argv[2], sys.argv[3] == "1"
s = json.load(open(path)) if os.path.exists(path) else {}
s.setdefault("env", {})["ANTHROPIC_BASE_URL"] = "http://localhost:3456"
s.setdefault("hooks", {})["PostToolUse"] = [{"hooks": [{"type": "command", "command": f"{script} --hook claude", "timeout": 45}]}]
status = os.path.join(os.path.dirname(path), "ponytail-statusline.sh")
if first:
    s["statusLine"] = {"type": "command", "command": f'bash "{status}"'}
json.dump(s, open(path, "w"), indent=2); open(path, "a").write("\n")
EOF
  ok "~/$d/settings.json"; first=0
done

say "5. Codex: handoff hook, ponytail and superpowers"
sed "s#@HOME@#$HOME#g" "$HERE/config/codex-hooks.json" > "$HOME/.codex/hooks.json"; ok "~/.codex/hooks.json"
if codex plugin list 2>/dev/null | grep -q 'ponytail@ponytail'; then ok "ponytail already in Codex"
else codex plugin marketplace add DietrichGebert/ponytail && codex plugin add ponytail@ponytail; ok "ponytail added to Codex"; fi
if codex plugin list 2>/dev/null | grep -q 'superpowers@openai-curated-remote *installed'; then ok "superpowers already in Codex"
else codex plugin add superpowers@openai-curated-remote; ok "superpowers added to Codex"; fi

say "6. Antigravity: ponytail and superpowers"
if (cd "$HOME" && "$BIN/agy" plugin list 2>/dev/null | grep -q ponytail); then ok "ponytail already in Antigravity"
else (cd "$HOME" && "$BIN/agy" plugin install https://github.com/DietrichGebert/ponytail); ok "ponytail added to Antigravity"; fi
if (cd "$HOME" && "$BIN/agy" plugin list 2>/dev/null | grep -q superpowers); then ok "superpowers already in Antigravity"
else (cd "$HOME" && "$BIN/agy" plugin install https://github.com/obra/superpowers); ok "superpowers added to Antigravity"; fi

say "6b. Optional providers (off in providers.json until you enable them in T3 Code too)"
if [ ! -x "$HOME/.opencode/bin/opencode" ] && ask "Install OpenCode (has free models, no login needed)?"; then
  curl -fsSL https://opencode.ai/install -o "$HOME/.cache/opencode-install.sh" && bash "$HOME/.cache/opencode-install.sh" --no-modify-path
  ln -sf "$HOME/.opencode/bin/opencode" "$BIN/opencode"
fi
if have opencode; then
  grep -q ponytail "$HOME/.config/opencode/opencode.json"* 2>/dev/null || (cd "$HOME" && opencode plugin -g @dietrichgebert/ponytail)
  ok "OpenCode $(opencode --version) with ponytail"
fi
if [ ! -x "$HOME/.grok/bin/grok" ] && ! have grok && ask "Install Grok Build (T3 Code needs a paid xAI plan for it)?"; then
  curl -fsSL https://x.ai/cli/install.sh -o "$HOME/.cache/grok-install.sh" && bash "$HOME/.cache/grok-install.sh"
fi
if have grok; then
  grep -q ponytail "$HOME/.grok/config.toml" 2>/dev/null || grok plugin install DietrichGebert/ponytail --trust
  grep -q 'enabled = \[.*ponytail' "$HOME/.grok/config.toml" 2>/dev/null || printf '\n[plugins]\nenabled = ["ponytail"]\n' >> "$HOME/.grok/config.toml"
  ok "Grok Build $(grok --version 2>/dev/null | head -1) with ponytail"
fi

say "7. teamclaude as a service, with a watchdog"
sed -e "s#@NODE@#$(command -v node)#" -e "s#@TEAMCLAUDE@#$(command -v teamclaude)#" -e "s#@PATH@#$PATH#" \
  "$HERE/systemd/teamclaude.service" > "$UNITS/teamclaude.service"
cp "$HERE/systemd/teamclaude-watchdog.service" "$HERE/systemd/teamclaude-watchdog.timer" "$UNITS/"
systemctl --user daemon-reload
systemctl --user enable --now teamclaude.service teamclaude-watchdog.timer
ok "teamclaude $(systemctl --user is-active teamclaude), watchdog timer $(systemctl --user is-active teamclaude-watchdog.timer)"
if [ "$(loginctl show-user "$USER" -p Linger --value 2>/dev/null)" != yes ]; then
  echo "   Your services start at boot only with 'linger' on (needs sudo once)."
  ask "Run 'sudo loginctl enable-linger $USER' now?" && sudo loginctl enable-linger "$USER"
fi
ok "linger: $(loginctl show-user "$USER" -p Linger --value 2>/dev/null)"

say "7b. T3 Code: MCP servers and providers"
# Adds what is missing to T3 Code's settings; never changes or removes what is there (so a stored
# context7 key stays). T3 Code is stopped while the file is written, so it can't overwrite it.
T3S="${T3CODE_HOME:-$HOME/.t3}/userdata/settings.json"
running=0; systemctl --user -q is-active t3code 2>/dev/null && running=1
[ $running = 1 ] && systemctl --user stop t3code
mkdir -p "$(dirname "$T3S")"
python3 -I - "$T3S" "$HERE/config/t3-settings.json" "$HOME" "${CLAUDE_DIRS[@]}" <<'EOF2'
import json, os, sys
path, tpl, home, dirs = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
s = json.load(open(path)) if os.path.exists(path) else {}
t = json.loads(open(tpl).read().replace("@HOME@", home))
oc = os.path.join(home, ".opencode/bin/opencode")
if os.path.exists(oc):  # T3 Code's service PATH lacks ~/.local/bin, so name the binary
    t["providerInstances"]["opencode"] = {"driver": "opencode", "displayName": "OpenCode", "enabled": True,
                                          "config": {"binaryPath": oc}}
for i, d in enumerate(dirs):  # one Claude provider per config folder; the first is T3's default "claudeAgent"
    name = d.lstrip(".").removeprefix("claude-")
    t["providerInstances"]["claudeAgent" if i == 0 else "claude_" + name] = {
        "driver": "claudeAgent", "displayName": "Claude " + name.capitalize(), "enabled": True,
        "usageAccess": "allowed", "config": {"homePath": "~/" + d}}
s.setdefault("mcpGatewayEnabled", t["mcpGatewayEnabled"])
for key in ("mcpServers", "providerInstances"):
    for k, v in t[key].items():
        if k not in s.setdefault(key, {}):
            s[key][k] = v; print(f"   + {key}.{k}")
json.dump(s, open(path, "w"), indent=2)
EOF2
[ $running = 1 ] && systemctl --user start t3code
ok "$T3S (context7 works without a key, slower; add CONTEXT7_API_KEY in T3 Code's MCP settings)"

say "8. Git identity"
if [ -z "$(git config --global user.name || true)" ] && [ -t 0 ]; then
  read -r -p "   Git name: " n; read -r -p "   Git email: " e
  git config --global user.name "$n"; git config --global user.email "$e"
fi
ok "git: $(git config --global user.name || echo unset) <$(git config --global user.email || echo unset)>"

if [ "$LOGIN" = 1 ]; then
  say "9. Logins (each one asks first; skip any that are already done)"
  have gh && ! gh auth status >/dev/null 2>&1 && ask "Sign GitHub CLI in (device code)?" && gh auth login --hostname github.com --git-protocol https --web
  while ask "Add a Claude subscription to teamclaude (one-year login; run once per account)?"; do
    read -r -p "   Name for it (for example max or pro): " n
    teamclaude login --long-lived --name "$n"
  done
  ask "Add an Anthropic API key to teamclaude as the last resort?" && teamclaude login --api
  for d in "${CLAUDE_DIRS[@]}"; do
    [ -f "$HOME/$d/.credentials.json" ] || ! ask "Sign ~/$d in to its claude.ai account (its plugins and connectors; type /login, then /exit)?" || CLAUDE_CONFIG_DIR="$HOME/$d" claude
  done
  ask "Sign Codex in?" && codex login
  ask "Start Antigravity once to sign in (type /exit when done)?" && (cd "$HOME" && "$BIN/agy")
  have grok && ask "Sign Grok Build in?" && grok login
  have opencode && ask "Sign OpenCode in (key from opencode.ai/console → Account → Personal API keys)?" && opencode auth login -p opencode
fi

say "10. Claude plugins (ponytail, superpowers) in every Claude folder"
# An account's own plugins arrive by sync after its login; this adds only what is still missing.
for d in "${CLAUDE_DIRS[@]}"; do
  export CLAUDE_CONFIG_DIR="$HOME/$d"
  list="$(claude plugin list 2>/dev/null)"
  if ! grep -q 'ponytail@' <<< "$list"; then
    claude plugin marketplace list 2>/dev/null | grep -q ponytail || claude plugin marketplace add DietrichGebert/ponytail
    claude plugin install ponytail@ponytail
  fi
  grep -q 'superpowers@' <<< "$list" || claude plugin install superpowers@anthropic-plugin-directory
  ok "~/$d: $(claude plugin list 2>/dev/null | grep -oE '(ponytail|superpowers)@[a-z-]+' | tr '\n' ' ')"
done
unset CLAUDE_CONFIG_DIR

say "Done. Now the steps only T3 Code can do: README.md, 'Finish in T3 Code'. Then run ./check.sh"
