#!/usr/bin/env bash
# Install selected parts as the current user. See docs/VPS-SETUP.md for prerequisites and logins.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
BIN="$HOME/.local/bin"
CFG="${XDG_CONFIG_HOME:-$HOME/.config}"
UNITS="$CFG/systemd/user"
T3_HOME="${T3CODE_HOME:-$HOME/.t3}"
export PATH="$BIN:$HOME/.npm-global/bin:$HOME/.opencode/bin:$HOME/.grok/bin:$PATH"

usage() {
  cat <<'HELP'
Usage: ./install.sh [--no-login] [--opencode-go] [component ...]
Default: t3code teamclaude claude-default claude-max claude-pro codex antigravity opencode serena ponytail agent-usage
Specify component names to install only those parts. 'grok' is opt-in and disabled in T3 Code.
Select companion parts together to wire them up (e.g. t3code codex serena ponytail agent-usage).
--opencode-go seeds the Go handoff model for a fresh OpenCode and agent-usage setup.
HELP
}
LOGIN=1
OPENCODE_GO=0
parts=()
for arg in "$@"; do
  case "$arg" in
    --help|-h) usage; exit 0 ;;
    --no-login) LOGIN=0 ;;
    --opencode-go) OPENCODE_GO=1 ;;
    t3code|teamclaude|claude-default|claude-max|claude-pro|codex|antigravity|opencode|serena|ponytail|agent-usage|grok) parts+=("$arg") ;;
    *) usage >&2; exit 2 ;;
  esac
done
if [ "${#parts[@]}" = 0 ]; then
  parts=(t3code teamclaude claude-default claude-max claude-pro codex antigravity opencode serena ponytail agent-usage)
fi
selected() { [[ " ${parts[*]} " == *" $1 "* ]]; }
if [ "$OPENCODE_GO" = 1 ]; then
  if ! selected opencode || ! selected agent-usage; then
    echo "--opencode-go requires selecting opencode and agent-usage." >&2
    exit 2
  fi
  parts+=(opencode-go)
fi
have() { command -v "$1" >/dev/null 2>&1; }
ask() { local answer; [ -t 0 ] && read -r -p "$* [y/N] " answer && [[ "$answer" == [yY] ]]; }
say() { printf '\n== %s\n' "$*"; }
settings() { python3 -I "$HERE/config/setup.py" "$@"; }
copy_missing() {
  if [ ! -e "$2" ] && [ ! -L "$2" ]; then cp "$1" "$2"; fi
}

if [ "$(id -u)" = 0 ]; then echo "Run the installer as your development user." >&2; exit 1; fi
for c in python3 curl; do have "$c" || { echo "Install $c first." >&2; exit 1; }; done
umask 077
mkdir -p "$BIN" "$CFG/t3-setup"
exec 9>"$CFG/t3-setup/install.lock"
flock 9
tmp="$(mktemp -d)"
resume_t3=0
cleanup() {
  if [ "$resume_t3" = 1 ]; then systemctl --user start t3code; fi
  rm -rf "$tmp"
}
trap cleanup EXIT
from_script() {
  local shell="$1" url="$2"; shift 2
  curl -fsSL "$url" -o "$tmp/install.sh"
  "$shell" "$tmp/install.sh" "$@"
}
for rc in "$HOME/.profile" "$HOME/.bashrc"; do
  path_line='export PATH="$HOME/.local/bin:$HOME/.npm-global/bin:$HOME/.opencode/bin:$HOME/.grok/bin:$PATH"'
  grep -Fxq "$path_line" "$rc" 2>/dev/null || printf '\n%s\n' "$path_line" >> "$rc"
done
# Interactive `claude` goes through teamclaude's account pool.
if selected teamclaude && ! grep -Fq "alias claude='teamclaude run --'" "$HOME/.bashrc" 2>/dev/null; then
  printf "\n# teamclaude alias\nalias claude='teamclaude run --'\n" >> "$HOME/.bashrc"
fi

claude_dirs=()
for d in claude-default claude-max claude-pro; do
  if selected "$d"; then
    if [ "$d" = claude-default ]; then claude_dirs+=(.claude); else claude_dirs+=(".$d"); fi
  fi
done
packages=()
if [ "${#claude_dirs[@]}" -gt 0 ] && ! have claude; then packages+=(@anthropic-ai/claude-code); fi
if selected codex && ! have codex; then packages+=(@openai/codex); fi
if selected teamclaude && ! have teamclaude; then packages+=(@karpeleslab/teamclaude); fi
if [ "${#packages[@]}" -gt 0 ]; then
  say "Install provider CLIs via npm"
  have npm || { echo "Install Node.js and npm first." >&2; exit 1; }
  npm install -g --prefix "$HOME/.npm-global" "${packages[@]}"
fi
if selected t3code && ! have t3; then from_script sh https://t3.codes/install.sh; fi
if selected antigravity && ! have agy; then from_script bash https://antigravity.google/cli/install.sh; fi
if selected opencode && ! have opencode; then from_script bash https://opencode.ai/install --no-modify-path; fi
# T3 Code needs OpenCode 2.0.18 or later.
if selected opencode && have opencode && [ "$(opencode --version 2>/dev/null | grep -oE '[0-9]+' | head -1)" -lt 2 ]; then opencode upgrade --major; fi
if selected grok && ! have grok; then from_script bash https://x.ai/cli/install.sh; fi
if selected serena && ! have uvx; then from_script sh https://astral.sh/uv/install.sh; fi

if selected agent-usage; then
  say "Configure agent-usage"
  install -m 755 "$HERE/bin/agent-usage" "$BIN/agent-usage"
  "$BIN/agent-usage" --self-test
  install -m 755 "$HERE/bin/dispatch" "$BIN/dispatch"
  "$BIN/dispatch" --self-test
  # After dispatch: loop drives the dispatch beside it, and t3-setup-gui queues tasks through loop.
  install -m 755 "$HERE/bin/loop" "$BIN/loop"
  "$BIN/loop" --self-test
  install -m 755 "$HERE/bin/strata-panel" "$BIN/strata-panel"
  "$BIN/strata-panel" --self-test
  install -m 755 "$HERE/bin/t3-setup-gui" "$BIN/t3-setup-gui"
  "$BIN/t3-setup-gui" --self-test
  install -m 755 "$HERE/bin/agent-workflow-stats" "$BIN/agent-workflow-stats"
  say "Install the /tmp cleaner and memory watchdog"
  "$HERE/bin/mem-watchdog" --self-test
  install -m 755 "$HERE/bin/mem-watchdog" "$BIN/mem-watchdog"
  mkdir -p "$UNITS"
  # These units belong to the watchdog, so updates replace them. The old tmpfiles rule ran via systemd-tmpfiles.
  for unit in t3-tmp-clean.service t3-tmp-clean.timer mem-watchdog.service mem-watchdog.timer; do
    install -m 644 "$HERE/systemd/$unit" "$UNITS/$unit"
  done
  old_rule="$CFG/user-tmpfiles.d/t3-tmp-clean.conf"
  if grep -q '^# Age-clean agent temp files in /tmp' "$old_rule" 2>/dev/null; then rm -f "$old_rule"; fi
  systemctl --user daemon-reload
  systemctl --user enable t3-tmp-clean.timer mem-watchdog.timer
  systemctl --user restart t3-tmp-clean.timer mem-watchdog.timer
  # The live provider config stays yours. Generate only rule files that are still missing.
  settings providers "$tmp/rules.json" "${parts[@]}"
  AGENT_USAGE_CONFIG="$tmp/rules.json" "$BIN/agent-usage" --install
fi

if selected teamclaude; then
  say "Install TeamClaude and its watchdog"
  settings teamclaude
  mkdir -p "$UNITS"
  unit="$UNITS/teamclaude.service"
  if [ ! -e "$unit" ] && [ ! -L "$unit" ]; then
    sed -e "s#@NODE@#$(command -v node)#" -e "s#@TEAMCLAUDE@#$(command -v teamclaude)#" -e "s#@PATH@#$PATH#" \
      "$HERE/systemd/teamclaude.service" > "$unit"
  fi
  for unit in teamclaude-watchdog.service teamclaude-watchdog.timer; do
    copy_missing "$HERE/systemd/$unit" "$UNITS/$unit"
  done
  systemctl --user daemon-reload
  systemctl --user enable --now teamclaude.service teamclaude-watchdog.timer
fi
if selected agent-usage && selected t3code; then
  for unit in agent-usage-watchdog.service agent-usage-watchdog.timer; do
    copy_missing "$HERE/systemd/$unit" "$UNITS/$unit"
  done
  systemctl --user daemon-reload
  systemctl --user enable --now agent-usage-watchdog.timer
fi

integrations=()
for dir in "${claude_dirs[@]}"; do
  settings claude "$dir" "${parts[@]}"
  mkdir -p "$HOME/$dir/agents"
  copy_missing "$HERE/config/claude-explore.md" "$HOME/$dir/agents/Explore.md"
  integrations+=("explore-$dir")
  if selected ponytail && [ "$dir" = .claude-max ]; then
    copy_missing "$HERE/config/ponytail-statusline.sh" "$HOME/$dir/ponytail-statusline.sh"
  fi
  if [ "$dir" != .claude ]; then
    if selected agent-usage; then integrations+=("hook-$dir"); fi
    if selected teamclaude; then integrations+=("proxy-$dir"); fi
  fi
done
if selected codex; then
  settings codex-defaults write
  if selected agent-usage; then
    settings codex
    integrations+=(hook-codex)
  fi
fi

if selected t3code; then
  say "Configure T3 Code"
  dropin="$UNITS/t3code.service.d/10-t3-setup-path.conf"
  changed=0
  [ -e "$dropin" ] || changed=1
  if settings t3 probe "$T3_HOME" "${parts[@]}"; then
    :
  else
    [ "$?" = 3 ] || exit 1
    changed=1
  fi
  if [ "$changed" = 1 ]; then
    if systemctl --user -q is-active t3code; then
      systemctl --user stop t3code
      resume_t3=1
    fi
    settings t3 write "$T3_HOME" "${parts[@]}"
    mkdir -p "$(dirname "$dropin")"
    copy_missing "$HERE/systemd/t3code-path.conf" "$dropin"
    systemctl --user daemon-reload
  fi
  # Let T3 generate its unit. Its launcher is tied to the installed runtime version.
  if ! systemctl --user is-enabled t3code >/dev/null 2>&1; then
    t3 service install --base-dir "$T3_HOME"
  else
    systemctl --user start t3code
  fi
  resume_t3=0
  for component in claude-max claude-pro codex antigravity opencode grok serena; do
    if selected "$component"; then integrations+=("t3-$component"); fi
  done
fi
if selected t3code || selected teamclaude; then
  if [ "$(loginctl show-user "$(id -un)" -p Linger --value)" != yes ]; then
    echo "For services to start at boot, run sudo loginctl enable-linger $(id -un)."
  fi
  # Agents and their builds run in user.slice; a low weight keeps live sites (system.slice) responsive.
  if [ "$(systemctl show user.slice -p CPUWeight --value)" != 10 ]; then
    echo "To give live sites CPU priority over agents, run sudo systemctl set-property user.slice CPUWeight=10."
  fi
fi

if [ "$LOGIN" = 1 ]; then
  say "Optional interactive logins"
  if selected teamclaude; then
    while ask "Add a subscription to TeamClaude?"; do
      read -r -p "Account label (e.g. max or pro): " label
      teamclaude login --long-lived --name "$label"
    done
    if ask "Add an Anthropic API credit account to TeamClaude?"; then teamclaude login --api; fi
  fi
  for dir in "${claude_dirs[@]}"; do
    if ask "Sign into ~/$dir (type /login then /exit)?"; then CLAUDE_CONFIG_DIR="$HOME/$dir" claude; fi
  done
  if selected codex && ask "Sign into Codex using a device code?"; then codex login --device-auth; fi
  if selected antigravity && ask "Sign into Antigravity?"; then (cd "$HOME" && agy); fi
  if selected opencode && ask "Sign into an OpenCode provider?"; then opencode auth login; fi
  if selected grok && ask "Sign into Grok Build?"; then grok login; fi
fi

if selected ponytail; then
  say "Install Ponytail in the selected providers"
  for dir in "${claude_dirs[@]}"; do
    (
      export CLAUDE_CONFIG_DIR="$HOME/$dir"
      if ! claude plugin list </dev/null 2>/dev/null | grep 'ponytail@' >/dev/null; then
        claude plugin marketplace list 2>/dev/null | grep ponytail >/dev/null || claude plugin marketplace add DietrichGebert/ponytail
        claude plugin install ponytail@ponytail
      fi
    )
  done
  if selected codex && ! codex plugin list </dev/null 2>/dev/null | grep 'ponytail@ponytail' >/dev/null; then
    codex plugin marketplace list 2>/dev/null | grep ponytail >/dev/null || codex plugin marketplace add DietrichGebert/ponytail
    codex plugin add ponytail@ponytail
  fi
  codex_toml="${CODEX_HOME:-$HOME/.codex}/config.toml"
  if selected codex && ! grep -Fq '[plugins."superpowers@openai-curated-remote"]' "$codex_toml" 2>/dev/null; then
    # OpenAI's curated plugins bring superpowers back; the owner dropped it everywhere.
    printf '\n[plugins."superpowers@openai-curated-remote"]\nenabled = false\n' >> "$codex_toml"
  fi
  if selected antigravity && ! (cd "$HOME" && agy plugin list </dev/null 2>/dev/null | grep 'ponytail (enabled' >/dev/null); then
    (cd "$HOME" && agy plugin install https://github.com/DietrichGebert/ponytail)
  fi
  if selected opencode; then settings opencode; fi
  for component in claude-default claude-max claude-pro codex antigravity opencode grok; do
    if selected "$component"; then integrations+=("ponytail-$component"); fi
  done
  if selected grok && ! grep -q ponytail "$HOME/.grok/config.toml" 2>/dev/null; then
    grok plugin install DietrichGebert/ponytail --trust
  fi
fi

if selected antigravity; then
  if (cd "$HOME" && agy plugin list </dev/null 2>/dev/null | grep 'superpowers (enabled' >/dev/null); then
    (cd "$HOME" && agy plugin disable superpowers)
  fi
  settings antigravity
fi

record="$CFG/t3-setup/components"
{ [ ! -f "$record" ] || cat "$record"; printf '%s\n' "${parts[@]}" "${integrations[@]}"; } | sort -u > "$tmp/components"
install -m 600 "$tmp/components" "$record"
say "See docs/VPS-SETUP.md for logins, T3 Connect and the final check."
