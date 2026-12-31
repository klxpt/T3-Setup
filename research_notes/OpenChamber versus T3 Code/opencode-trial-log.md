# OpenChamber trial log: items 2 and 11

Date: 2026-12-31 (Europe/Prague)
OpenChamber CLI: 2.12.1, installed as `@openchamber/web@2.12.1`.
Host: Windows; the existing shared OpenCode service was never restarted or modified.

## Install

Commands run verbatim (the first two package probes failed as expected; the third worked):

```text
PS> npm view openchamber name version bin
PS> npm view @openchamber/cli name version bin
PS> npm search openchamber --json
PS> npm install --global @openchamber/web@2.12.1
PS> openchamber --version
```

Trimmed output:

```text
npm view openchamber: E404 Not Found
npm view @openchamber/cli: E404 Not Found
npm search: @openchamber/web 2.12.1
added 10 packages in 35s
2.12.1
```

The report/source notes named `@openchamber/web`; that is the package that installed the `openchamber` executable.

## Item 11 — headless auth

### CLI flag check and startup integration

Commands run verbatim:

```text
PS> openchamber startup --help
PS> openchamber startup enable --help
PS> openchamber session create --help
PS> openchamber startup status --json
PS> openchamber startup enable --api-only --port 3000
```

Relevant output:

```text
startup enable options: --port, --host, --ui-password, --api-only, --no-env-snapshot, --json, --quiet
session create options: --dir, --title, --wait, --model, ...; global output includes --port and --json
startup status: {"supported":true,"platform":"windows","enabled":false}
startup enable: schtasks.exe /Create ... failed: ERROR: P��stup byl odep�en. (Access is denied.)
```

This CLI has no `--ui-password-file` flag. I read the password from a scratch file into `OPENCHAMBER_UI_PASSWORD`; the command itself received the value through `--ui-password`. The exact setup form was:

```text
PS> New-Item -ItemType Directory -Force $env:TEMP\opencode\oc-trial; Set-Content -NoNewline $env:TEMP\opencode\oc-trial\ui-password.txt '...'; $env:OPENCHAMBER_DATA_DIR=...; $env:OPENCHAMBER_UI_PASSWORD=Get-Content ...; $env:OPENCODE_HOST=(Get-Content $env:USERPROFILE/.local/state/opencode/service.json | ConvertFrom-Json).url; $env:OPENCODE_SKIP_START='true'; openchamber startup enable --api-only --port 3000
```

Because `startup enable` could not create the Windows scheduled task, I ran the same API-only server in the foreground, still with the required safety variables, against an isolated scratch OpenCode server (port 28895; no model/prompt was sent):

```text
PS> openchamber serve --foreground --api-only --port 3000 --ui-password (password-file contents) with OPENCODE_HOST + OPENCODE_PASSWORD + OPENCODE_SKIP_START
```

The server reported `OpenChamber server listening on 127.0.0.1:3000`, `UI password protection enabled`, and `Using external OpenCode server ... (skip-start mode)`.

Non-TTY session/auth commands run verbatim (password values are intentionally redacted in this log):

```text
PS> openchamber session create --port 3000 --ui-password (password-file contents) --dir %TEMP%\opencode\oc-trial\scratch-session --title headless-auth-probe --json
PS> openchamber session list --port 3000 --ui-password (password-file contents) --dir %TEMP%\opencode\oc-trial\scratch-session --with-status --json
```

Trimmed output:

```json
{"status":"ok","sessionId":"ses_d353b91a7ffeVQC7KwStqQgISL","promptDispatched":false,"dispatchedAsCommand":false,"title":"headless-auth-probe"}
{"status":"ok","sessions":[{"id":"ses_d353b91a7ffeVQC7KwStqQgISL","status":{"type":"idle"}}]}
```

Polling cadence command (three polls, two seconds apart) and result:

```text
PS> 1..3 | ForEach-Object { openchamber session status --port 3000 --ui-password (password-file contents) --session ses_d353b91a7ffeVQC7KwStqQgISL --dir %TEMP%\opencode\oc-trial\scratch-session --json; Start-Sleep -Seconds 2 }
poll 1: {"status":"ok","sessionStatus":{"type":"idle"}}
poll 2: {"status":"ok","sessionStatus":{"type":"idle"}}
poll 3: {"status":"ok","sessionStatus":{"type":"idle"}}
```

No 15-minute lockout was observed; all three polls authenticated successfully. No model tokens were used (`promptDispatched:false`).

**Item 11 verdict: FAIL for the requested startup integration; PASS for the headless password-auth API path.** The blocker is Windows `schtasks` access denied, not OpenChamber HTTP authentication.

## Item 2 — CLI discovery of a desktop-managed instance

Commands run verbatim:

```text
PS> Get-ChildItem $env:LOCALAPPDATA -Force | Where-Object Name -Match openchamber
PS> Get-ChildItem $env:APPDATA -Force | Where-Object Name -Match openchamber
PS> openchamber status --json
PS> openchamber session list --ui-password (password-file contents) --dir %TEMP%\opencode\oc-trial\scratch-session --with-status --json
```

Trimmed output:

```text
LOCALAPPDATA contains C:\Users\0klxpt0\AppData\Local\openchamber\ (only V8 compile-cache files)
APPDATA contains no OpenChamber directory
openchamber status: {"status":"ok","state":"stopped","runningCount":0,"instances":[]}
session list without --port: {"status":"ok", ... "status":{"type":"idle"}}
```

The CLI can connect without `--port` when the manually started local instance is on its default port 3000. No OpenChamber desktop-managed instance, stored desktop bearer token, or desktop-managed port was present to discover on this machine, so the desktop-token discovery path could not be confirmed. The explicit `--port 3000` form also succeeded as shown under item 11.

**Item 2 verdict: FAIL (not testable as desktop discovery; no desktop-managed instance is installed/running).** The non-desktop default-port connection itself passed.

## Surprises and exact human rerun commands

- `openchamber` and `@openchamber/cli` are not npm packages; `@openchamber/web` is the package that supplies the CLI.
- The documented startup help has no password-file option. Reading a file into `OPENCHAMBER_UI_PASSWORD` and passing `--ui-password` is the workable Windows equivalent.
- `startup enable` attempted a real Task Scheduler registration and failed with access denied.
- Pointing OpenChamber at the shared service URL from `service.json` with `OPENCODE_SKIP_START=true` did not authenticate the upstream by itself (OpenCode returned 401). The isolated probe required `OPENCODE_PASSWORD` as well. The shared service was never restarted.

Human rerun (after choosing a password file and an OpenCode upstream password; do not use a model/prompt):

```powershell
npm install --global @openchamber/web@2.12.1
$trial = Join-Path $env:TEMP 'opencode\oc-trial'
New-Item -ItemType Directory -Force $trial | Out-Null
$pwFile = Join-Path $trial 'ui-password.txt'
$env:OPENCHAMBER_UI_PASSWORD = (Get-Content -Raw $pwFile).Trim()
$env:OPENCHAMBER_DATA_DIR = $trial
$env:OPENCODE_HOST = 'http://127.0.0.1:28895'
$env:OPENCODE_PASSWORD = '<upstream OpenCode password>'
$env:OPENCODE_SKIP_START = 'true'
openchamber startup enable --api-only --port 3000
# If Windows denies schtasks, run this in a foreground shell instead:
openchamber serve --foreground --api-only --port 3000 --ui-password $env:OPENCHAMBER_UI_PASSWORD
$scratch = Join-Path $trial 'scratch-session'
New-Item -ItemType Directory -Force $scratch | Out-Null
git -C $scratch init
openchamber session create --port 3000 --ui-password $env:OPENCHAMBER_UI_PASSWORD --dir $scratch --title headless-auth-probe --json
openchamber session list --port 3000 --ui-password $env:OPENCHAMBER_UI_PASSWORD --dir $scratch --with-status --json
openchamber session status --port 3000 --ui-password $env:OPENCHAMBER_UI_PASSWORD --session <session-id> --dir $scratch --json
```
