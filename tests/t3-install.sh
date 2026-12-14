#!/usr/bin/env bash
# Isolated regression checks for the T3 section of install.sh (temp HOME, fake systemctl).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ORIG_PATH="$PATH"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

fail() { echo "FAIL: $*" >&2; exit 1; }
contains() { grep -Fq -- "$1" <<<"$2" || fail "missing '$1' in output: $2"; }
count() { grep -Fc -- "$1" "$2" 2>/dev/null || true; }

new_home() {
  HOME_DIR="$WORK/case-$1"
  dropin="$HOME_DIR/.config/systemd/user/t3code.service.d/10-t3-setup-path.conf"
  mkdir -p "$HOME_DIR/.local/bin" "$HOME_DIR/fake" "$HOME_DIR/tmp" "$HOME_DIR/.config"
  touch "$HOME_DIR/fake/systemctl.log" "$HOME_DIR/fake/t3.log"
  cat > "$HOME_DIR/.local/bin/systemctl" <<'EOF'
#!/usr/bin/env bash
printf '%s\n' "$*" >> "$HOME/fake/systemctl.log"
case "$*" in
  *" is-active t3code"*) [ -e "$HOME/fake/active" ] && exit 0 || exit 3 ;;
  *" is-enabled t3code"*) [ -e "$HOME/fake/enabled" ] && exit 0 || exit 1 ;;
  *" daemon-reload") exit 0 ;;
  *" start t3code") touch "$HOME/fake/started"; exit 0 ;;
  *" stop t3code"|*" restart t3code") echo "forbidden systemctl call: $*" >&2; exit 99 ;;
  *"show user.slice"*) echo 10; exit 0 ;;
  *) exit 0 ;;
esac
EOF
  cat > "$HOME_DIR/.local/bin/t3" <<'EOF'
#!/usr/bin/env bash
printf '%s\n' "$*" >> "$HOME/fake/t3.log"
exit 0
EOF
  cat > "$HOME_DIR/.local/bin/loginctl" <<'EOF'
#!/usr/bin/env bash
echo yes
EOF
  chmod +x "$HOME_DIR/.local/bin/systemctl" "$HOME_DIR/.local/bin/t3" "$HOME_DIR/.local/bin/loginctl"
}

write_settings() {
  env -i HOME="$HOME_DIR" XDG_CONFIG_HOME="$HOME_DIR/.config" TMPDIR="$HOME_DIR/tmp" \
    PATH="$HOME_DIR/.local/bin:$ORIG_PATH" \
    python3 -I "$ROOT/config/setup.py" t3 write "$HOME_DIR/.t3" t3code
}

run_install() {
  set +e
  OUTPUT="$(env -i HOME="$HOME_DIR" XDG_CONFIG_HOME="$HOME_DIR/.config" TMPDIR="$HOME_DIR/tmp" \
    PATH="$HOME_DIR/.local/bin:$ORIG_PATH" \
    bash "$ROOT/install.sh" --no-login t3code 2>&1)"
  STATUS=$?
  set -e
}

assert_never_stopped() {
  [ "$(count stop "$HOME_DIR/fake/systemctl.log")" = 0 ] || fail "systemctl stop was called"
  [ "$(count restart "$HOME_DIR/fake/systemctl.log")" = 0 ] || fail "systemctl restart was called"
}

# probe=3 while T3 runs: refuse before touching settings or the drop-in.
new_home refuse
touch "$HOME_DIR/fake/active" "$HOME_DIR/fake/enabled"
run_install
[ "$STATUS" != 0 ] || fail "running T3 should refuse settings changes"
contains "T3 Code is running" "$OUTPUT"
contains "outside T3 Code" "$OUTPUT"
[ ! -e "$HOME_DIR/.t3/userdata/settings.json" ] || fail "settings written while T3 was running"
[ ! -e "$dropin" ] || fail "drop-in wrote while T3 was running"
assert_never_stopped
[ "$(count daemon-reload "$HOME_DIR/fake/systemctl.log")" = 0 ] || fail "daemon-reload ran on refusal"
[ "$(count "start t3code" "$HOME_DIR/fake/systemctl.log")" = 0 ] || fail "start ran on refusal"
[ ! -s "$HOME_DIR/fake/t3.log" ] || fail "t3 command ran on refusal"

# probe=3 while T3 is down: initial offline install writes settings and the drop-in.
new_home offline
run_install
[ "$STATUS" = 0 ] || fail "offline install failed: $OUTPUT"
grep -Fq '"idleCompaction": "onReturn"' "$HOME_DIR/.t3/userdata/settings.json" || fail "settings missing after offline install"
cmp -s "$ROOT/systemd/t3code-path.conf" "$dropin" || fail "PATH drop-in not installed"
contains "takes effect the next time T3 Code starts" "$OUTPUT"
assert_never_stopped
[ "$(count daemon-reload "$HOME_DIR/fake/systemctl.log")" = 1 ] || fail "daemon-reload not run once"
grep -Fq "service install --base-dir $HOME_DIR/.t3" "$HOME_DIR/fake/t3.log" || fail "t3 service install not called"

# Missing drop-in alone while T3 runs: copy it, reload, notify, leave settings alone.
new_home dropin
write_settings
touch "$HOME_DIR/fake/active" "$HOME_DIR/fake/enabled"
chmod 444 "$HOME_DIR/.t3/userdata/settings.json"
before="$(cat "$HOME_DIR/.t3/userdata/settings.json")"
run_install
[ "$STATUS" = 0 ] || fail "missing drop-in install failed: $OUTPUT"
cmp -s "$ROOT/systemd/t3code-path.conf" "$dropin" || fail "PATH drop-in not installed"
[ "$(cat "$HOME_DIR/.t3/userdata/settings.json")" = "$before" ] || fail "settings changed for missing drop-in"
[ "$(stat -c %a "$HOME_DIR/.t3/userdata/settings.json")" = 444 ] || fail "settings file was rewritten"
contains "takes effect the next time T3 Code starts" "$OUTPUT"
assert_never_stopped
[ "$(count daemon-reload "$HOME_DIR/fake/systemctl.log")" = 1 ] || fail "daemon-reload not run once"
[ "$(count "start t3code" "$HOME_DIR/fake/systemctl.log")" = 1 ] || fail "start should remain a no-op for running T3"
[ ! -s "$HOME_DIR/fake/t3.log" ] || fail "t3 service install ran for an enabled service"

# No-op case: existing settings and drop-in run nothing and stay unchanged.
new_home noop
write_settings
mkdir -p "$(dirname "$dropin")"
printf 'keep me\n' > "$dropin"
touch "$HOME_DIR/fake/active" "$HOME_DIR/fake/enabled"
chmod 444 "$HOME_DIR/.t3/userdata/settings.json"
before="$(cat "$HOME_DIR/.t3/userdata/settings.json")"
run_install
[ "$STATUS" = 0 ] || fail "no-op install failed: $OUTPUT"
[ "$(cat "$HOME_DIR/.t3/userdata/settings.json")" = "$before" ] || fail "settings changed in no-op case"
[ "$(cat "$dropin")" = "keep me" ] || fail "existing drop-in was replaced"
assert_never_stopped
[ "$(count daemon-reload "$HOME_DIR/fake/systemctl.log")" = 0 ] || fail "daemon-reload ran in no-op case"
[ "$(count "start t3code" "$HOME_DIR/fake/systemctl.log")" = 1 ] || fail "start should remain a no-op for running T3"
[ ! -s "$HOME_DIR/fake/t3.log" ] || fail "t3 service install ran in no-op case"

echo "PASS: tests/t3-install.sh"
