# Xiaomi Bootloader Unlock CLI — build brief

Target: owner's **Redmi Note 14 Pro 5G** (codename `boss`/`pine`, China SKU), global MI Community
account. Rust terminal CLI, Windows-first (owner machine), Linux-compatible. New repo:
`C:\Users\0klxpt0\Documents\Coding\Xiaomi-Unlock`.

Goal: capture the account's session cookies from the owner's logged-in browsers, then fire the
bootloader-unlock application the instant Xiaomi's daily quota resets at **00:00 Beijing**
(= 16:00 UTC previous day), with sub-200 ms accuracy, retry logic, and a fastboot audit command.

All facts below were verified from source against `JoshRob297/hyperos-bl-sniper` (Python reference
implementation, read line by line), `MiForge/MiCommunityTool` docs, and the `mobilteknolojileri` /
`xzellei` unlockers. The Python reference is the behavioural spec; this brief is the Rust build.

---

## 1. CLI surface (clap, subcommands)

```
miunlock login          capture session from browser cookie DBs (auto) or paste cookies (manual)
miunlock status          validate session, print account state (is_pass / button_state / deadline)
miunlock apply [--now]   POST apply/bl-auth; with --now fire immediately, else wait for next 00:00 BJT
miunlock fire --at "00:00 +08" [--delay-ms N]   timed burst at an explicit wall time (default next BJT midnight)
miunlock verify          fastboot/adb audit of official unlock state (ahaUnlock cluster)
miunlock schedule        register OS daily task (schtasks on Windows; cron on Linux) for T-2 min runs
miunlock unschedule      remove it
```

`fire` is the sniper loop. `apply --now` is the manual/debug path (same request, no wait).

### Config file
`config.json` next to the exe (mode 0600 on Unix):

```json
{
  "auth": {
    "userId": "...", "cUserId": "...",
    "new_bbs_serviceToken": "...", "passToken": "...",
    "deviceId": "<sha1 uppercase 32 hex>",
    "versionCode": "500439", "versionName": "5.4.39",
    "obtained_at": 1767225600
  },
  "sniper": { "mode": "double_tap", "tap_interval_ms": 100 },
  "calibration": { "auto_tune": true, "bias_ms": 0.0, "winning_telemetry": null, "history": [] }
}
```

## 2. Authentication & session

### Cookie capture (login)
Primary path — read the owner's browser cookie stores (all profiles):

| Browser | Windows cookie DB | Notes |
|---|---|---|
| Chrome | `%LOCALAPPDATA%\Google\Chrome\User Data\*\Cookies` | SQLite, `encrypted_value` |
| Edge | `%LOCALAPPDATA%\Microsoft\Edge\User Data\*\Cookies` | same schema |
| Brave | `%LOCALAPPDATA%\BraveSoftware\Brave-Browser\User Data\*\Cookies` | same schema |
| Firefox | `%APPDATA%\Mozilla\Profiles\*.default*\cookies.sqlite` | plain values |

1. Copy each `Cookies` file to a temp dir first (Chrome locks it with WAL).
2. Query: `SELECT host_key, name, encrypted_value, value FROM cookies WHERE host_key LIKE '%xiaomi.com%'`.
3. Values needed: `userId`, `cUserId`, `new_bbs_serviceToken`, `passToken` (last two from the
   `.mi.com` / `c.mi.com` hosts; `serviceToken` accepted as fallback for the service token).
4. Decryption (Chromium v10/v20, app-bound encrypted):
   - AES key = `CryptUnprotectData` (DPAPI, `windows-sys` + `Crypt32`) over the bytes
     `"Chrome"` → no; the key lives in `%LOCALAPPDATA%\...\User Data\Local State` → JSON →
     `os_crypt.encrypted_key`, itself DPAPI-decrypted.
   - v10/v20 payload = `"DPAPI"` prefix 3 bytes + 12-byte nonce + ciphertext + 16-byte tag →
     AES-256-GCM decrypt. (Edge: prefix `"DPAPI"` too.)
   - Chrome ≥127 app-bound (`os_crypt.app_bound_encrypted_key`): if present, prefer the
     legacy v20 path with the `Local State` key; Chrome still writes v20 copies for cookies
     read by web content. If a profile only has v20-AB keys, fall back to manual paste.
   - Firefox: values are plaintext; no DPAPI.
5. Scan profiles in order; first complete set wins. Require `new_bbs_serviceToken` + `userId`;
   `passToken` optional but enables auto-renewal (strongly preferred).

Fallback path — manual paste: prompt for `userId`, `new_bbs_serviceToken`, optional `passToken`
(getpass-style hidden input), validate immediately via `status` before saving.

### deviceId (deterministic, must match the official app's shape)
```
seed = format!("Xiaomi_HyperOS_Device_{user_id}_Sniper")
deviceId = sha1(seed).bytes → int → "{:032X}"   // 32 hex chars, uppercase
```

### Headers (every API call — copied from the official Mi Community app)
```
User-Agent: Mozilla/5.0 (Linux; Android 14; 24069PC21G) AppleWebKit/537.36
            (KHTML, like Gecko) Version/4.0 Chrome/128.0.6613.88 Mobile Safari/537.36
            Xiaomi/MiuiForum/5.4.39
Cookie: new_bbs_serviceToken=<tok>;versionCode=500439;versionName=5.4.39;deviceId=<32hex>;
Content-Type: application/json;charset=utf-8
Accept: application/json
Origin: https://c.mi.com
Referer: https://c.mi.com/
```

### Session validation & refresh
- **Validate:** `GET https://sgp-api.buy.mi.com/bbs/api/global/user/bl-switch/state`
  with the headers above. `code == 0` → valid.
- **Refresh (passToken, no browser):** `GET https://account.xiaomi.com/pass/serviceLogin?sid=16391&_json=true`
  with `Cookie: userId=<id>; passToken=<pt>`. Response JSON starts with `&&&START&&&` prefix —
  strip it. Follow `location` if present (capture Set-Cookie). New token in
  `new_bbs_serviceToken`/`serviceToken` cookie or JSON field.
- API code `100004` = token expired → auto-refresh once if passToken present, else exit with
  "run miunlock login".
- API code `100001` = invalid request format (headers wrong).
- Proactive renewal: if `obtained_at + 5 days` < next fire time + 2 h margin, refresh first.

### Auth params note (two service ids in the wild)
- `sid=18n_bbs_global` — used by `migate`-style gateway logins (miui.com pass flow).
- `sid=16391` — used by hyperos-bl-sniper's refresh endpoint. Use **16391** for refresh
  (verified in the reference); note `18n_bbs_global` in README.

## 3. The apply call (the "shot")

```
POST https://sgp-api.buy.mi.com/bbs/api/global/apply/bl-auth
Content-Type: application/json;charset=utf-8
<headers from §2>

{"is_retry": false}
```

Response envelope: `{"code": <transport-ish>, "data": {"apply_result": N, "deadline_format": "..."}}`.

`data.apply_result` meanings (verified against the reference implementation):

| N | Meaning | Action |
|---|---|---|
| 1 | **Approved — quota secured** | Win. Print deadline. Stop. |
| 2 | Account error / rate-limited | Print deadline if present. |
| 3 | Quota exhausted (window closed / saturated) | Check silent approval (verify). |
| 4 | Apply failed | Retry next day / `--delay-ms` tuning. |
| 5 | Retry in a minute | Re-shoot with `{"is_retry": true}` once, 60 s later. |
| 6 | Risk control | Back off: no VPN/DNS/network switch near reset. |

`state/bl-switch/state` payload (`data` object): `is_pass` (1 = approved/unlock window open;
4 = pending flow), `button_state` (1 = eligible, 2 = temp-blocked until `deadline_format`,
3 = account younger than 30 days), `deadline_format`. Unknown states: fire anyway (single shot).

## 4. Timing engine (the sniper)

Beijing midnight has no DST: 00:00 BJT = 16:00 UTC of the previous day. Target epoch:
```
next 16:00:00.000 UTC that is strictly in the future
```

### Clock sync
- **NTP**: query `time.google.com`, `pool.ntp.org`, `time.cloudflare.com`, `time.apple.com`
  (UDP 123, 2 s timeout each, first success wins). Offset = (T_ntp − (t_send+t_recv)/2).
- **HTTP Date skew (cheap secondary):** parse the `Date` header of any API response;
  `server_epoch < target` means we arrived early by ≥1 s → add bias.

### Fire sequence (from the reference `cmd_run`, port faithfully)
1. Validate session; auto-refresh on 100004.
2. Check state; if APPROVED → unschedule + exit; if blocked → exit with message.
3. **Deep sleep** while > 15 min remain: sleep in 15-min chunks, re-sync NTP on wake, log local time.
4. **TCP profiling** (last 15 min → T−12 s): pure TCP connect to `sgp-api.buy.mi.com:443`,
   measure SYN-ACK RTT, keep last 5 samples, sleep ~15 s between. **Zero HTTP requests** —
   no WAF/rate-limit triggers.
5. **TLS prewarm** at T−12 s: two independent TLS connections (sockets A + B) established and
   left keep-alive. (reqwest: one client with `pool_idle_timeout` set high; build two clients,
   or one client + one raw `rustls` conn. Keep it simple: two `reqwest::Client`s, each with
   `http2_keep_alive_interval(30s)`.)
6. **Lead-time compensation:** `one_way = avg_rtt/2`, clamp to [80 ms, 220 ms] (fallback 135 ms);
   `trigger = target − one_way − bias_ms/1000`.
7. **Busy-wait** until `trigger`: sleep until 2 s remain, 5 ms sleeps until 50 ms remain,
   then spin on `Instant` (monotonic; convert wall target via midpoint-sampled offset like the
   reference — Windows `time.time()` has ~15 ms granularity, `Instant` does not).
8. **Double-tap burst**: shot 1 on socket A (`{"is_retry": false}`), then socket B fires
   `tap_interval_ms` (default 100) later (`{"is_retry": true}` — the reference's secondary
   carries is_retry=true). Collect both responses; winner = first `apply_result == 1`
   (SHOT_1_PRIMARY beats SHOT_2_SECONDARY).
9. **Feedback loop** (per night, persisted in config): if server `Date` header shows the request
   arrived before midnight → `bias_ms += 60` (cap 180); if inside window but exhausted → keep.
   On win → save `winning_telemetry`, unschedule.
10. `apply_result == 3` → suggest `verify` (silent approval possible: `/api/v3/ahaUnlock`
    code `20036` = approval waiting, shows `waitHour`, default 72).

### Calibration defaults
`bias_ms = 0`, `auto_tune = true`, step +60 ms, max +180 ms. Owner can pin with `--delay-ms`.

## 5. `verify` (fastboot audit)

- Detect device: `adb devices` (states: `device`, `unauthorized`, absent) and `fastboot devices`.
  If ADB `unauthorized` → print "accept the RSA dialog on the phone", poll 35 s.
  If ADB `device` → `adb reboot bootloader`, wait for `fastboot devices` serial.
- Query the official unlock audit endpoint (same cookie auth, `sid=16391`):
  `/bbs/api/global/user/bl-switch/info` — or the ahaUnlock audit the reference uses; codes:
  - `20036` → approved, waiting `waitHour` (default 72) → print projected unlock date/time local.
  - `0` → ready to unlock immediately → `fastboot oem device info` style guidance.
  - `20041` → phone number missing on account.
- After audit: `fastboot reboot` back to Android (ask user).
- Post-approval rules (README): bind the phone via **mobile data, not Wi-Fi** (the unlock
  permission binds to the network the app saw), wait up to 72 h, then
  `fastboot oem device info` must show `unlocked|Yes`, then `fastboot flashing unlock`.

## 6. Scheduler

Windows: `schtasks /Create /TN "MiUnlock" /TR "<exe> fire" /SC DAILY /ST <local time of 15:58 UTC>`
(2 minutes before reset, so the process is awake in deep-sleep mode; it self-waits to T−12 s).
Linux: crontab line, same idea. `schedule`/`unschedule` register/remove; `fire` detects it's
already running (lock file next to config) to honour the single-instance-per-account rule.

## 7. Anti-ban rules (README section, enforced by design)

- One instance per account (lock file).
- No network switch / VPN / custom DNS between the state check and the shot.
- TCP-only RTT probing (no HTTP GETs before the window).
- If code 6 (risk control): back off a full day, don't hammer.
- If code 3 at the window: verify once for silent approval; don't re-shoot immediately.

## 8. Crates (keep the tree small)

| Crate | Why |
|---|---|
| `clap` (derive) | subcommands |
| `reqwest` + `rustls-tls` | HTTPS, keep-alive pools, header control |
| `rusqlite` (bundled) | read browser cookie DBs |
| `sha1` + `hex` | deviceId |
| `windows-sys` (Win32_Crypto, Win32_Foundation) | DPAPI `CryptUnprotectData` |
| `aes` + `cbc`/`gcm` (RustCrypto) or `windows` app-bound fallback | Chromium cookie AES-GCM |
| `serde` + `serde_json` | config.json |
| `anyhow` + `thiserror` | errors |
| `chrono` or `time` | BJT math (fixed +8, no DST) |
| `tokio` (rt only, via reqwest) | async fire loop — or keep sync + threads if simpler |
| `ureq` optional | the NTP probe is UDP; do it with `std::net::UdpSocket` manually (48-byte packet, parse word 10/11) — no crate needed |

`reqwest` blocking feature is fine for the whole CLI; the only concurrency is the two-socket
double-tap → `std::thread` + channels is enough, no async runtime.

## 9. Testing (must-have, not optional)

- Unit: deviceId formula (golden vector), BJT midnight calc (incl. day wrap), NTP packet parse
  (golden packet), cookie DB value decryption (fixture encrypted blob + key), header builder,
  `is_pass`/`button_state` interpretation table, apply_result code table, calibration bias steps.
- Integration: `status`/`apply` against a local mock HTTP server (record request headers,
  replay canned JSON) — `miunlock status --base-url http://127.0.0.1:PORT`.
- `--dry-run` on `fire`: full sequence with the shot request printed, no network.
- Live acceptance: owner runs `login` + `status` against the real account once.

## 10. Reference sources (for the building session)

- `JoshRob297/hyperos-bl-sniper` — Python reference; `core/auth.py`, `core/network.py`,
  `core/ntp.py`, `core/calibration.py`, `core/scheduler.py`, `cli.py`. Read them; port, don't
  re-invent. (GPL — reimplementation of API facts is fine; keep the Rust tree idiomatic.)
- `MiForge/MiCommunityTool` — `docs/library.md`, `docs/miapply.md` (API/library reference).
- Endpoints quick list:
  - state: `GET https://sgp-api.buy.mi.com/bbs/api/global/user/bl-switch/state`
  - apply: `POST https://sgp-api.buy.mi.com/bbs/api/global/apply/bl-auth` body `{"is_retry":false}`
  - refresh: `GET https://account.xiaomi.com/pass/serviceLogin?sid=16391&_json=true`
  - login (password, if ever needed): `POST https://account.xiaomi.com/pass/serviceLoginAuth2`
    (form: `user`, `password` MD5-hex, `sid=18n_bbs_global`, `_json=true`)

## 11. Scope cut (what the CLI does NOT do)

- No GUI, no i18n, no notifications (print to stdout; owner watches the terminal).
- No `migate` gateway login (cookie capture + manual paste covers it; sid=18n_bbs_global login
  is a later addition).
- No multi-account.
- No Android-side automation (no MiUnlockApp.apk path) — fastboot audit + manual `flashing unlock`.

## 12. Deliverable definition of done

- `cargo build --release` clean (no warnings), `cargo test` green on Windows.
- README with: setup (login via captured cookies), usage per subcommand, anti-ban rules,
  fastboot post-unlock steps.
- `Xiaomi-Unlock` repo: `git init`, initial commit, README. GitHub remote optional (owner's call).
- Smoke acceptance (owner, once): `login` (cookies found + decrypted + `status` shows
  account name/quota), `fire --dry-run` prints the whole scheduled sequence.