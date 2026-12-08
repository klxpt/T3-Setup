<div align="center">

# T3-Setup

**One command to rebuild a multi-agent coding server for [T3 Code](https://t3.codes).**
Claude Code, Codex, Antigravity and OpenCode share one rulebook, hand work to each other when
a usage limit nears, and pick the best-fitting model for every helper.

![Linux](https://img.shields.io/badge/Linux-Ubuntu%2024.04-E95420?logo=ubuntu&logoColor=white)
![Arch](https://img.shields.io/badge/arch-ARM64%20%7C%20x86__64-555)
![Bash](https://img.shields.io/badge/Bash-4EAA25?logo=gnubash&logoColor=white)
![Python](https://img.shields.io/badge/Python-stdlib%20only-3776AB?logo=python&logoColor=white)
![systemd](https://img.shields.io/badge/systemd-user%20services-30D475)
![Oracle Cloud](https://img.shields.io/badge/runs%20on-OCI%20Always%20Free-F80000?logo=oracle&logoColor=white)

[Features](#-features) · [How it works](#-how-it-works) · [Install](#-install) ·
[VPS setup](#%EF%B8%8F-vps-setup-in-7-steps) · [Commands](#-everyday-commands) · [Docs](#-docs)

</div>

---

## ✨ Features

| | Feature | What you get |
|---|---|---|
| 🔄 | **Handoffs between providers** | Near a usage limit, the agent commits, pushes, writes a continuation prompt and switches **the same T3 thread** to the next free provider. |
| 🏊 | **One pool of Claude accounts** | [teamclaude](https://github.com/KarpelesLab/teamclaude) puts every Claude Max/Pro account behind one local proxy and moves on at 98 %; the Anthropic API credit comes last. |
| 🧭 | **Task routing** | `agent-usage --route <task>` picks the model for each helper (plan, build, debug, review, ui, spec, tests, research, visual, small) and takes turns so every subscription gets used. |
| 🔍 | **Cross-family review** | Work is reviewed by a model from another family (Claude ↔ GPT ↔ Gemini), and every branch gets a deep review before its pull request. |
| 🐕 | **Limit watchdog** | Every 2 min it finds threads that stopped on a usage limit nobody caught and moves them to the next free provider. |
| 📜 | **One rulebook for every agent** | `agent-usage --install` writes the same global rules into each agent's rule file from one template. |
| 🪶 | **Ponytail everywhere** | Every agent writes the smallest complete change, at level *full*. |
| 🧩 | **Pick what you install** | Every component is optional; choosing companions together wires them up. Reruns keep your settings and logins. |
| 🌍 | **Remote from anywhere** | T3 Connect tunnel: desktop, web or phone, no public port open. |

## 🧠 How it works

```mermaid
flowchart LR
    you(["📱 You<br/>desktop · web · phone"]) -->|"T3 Connect tunnel"| t3
    subgraph vps["🖥️ Linux VPS · dev account"]
        t3["T3 Code<br/>user service"] --> cc["Claude Code"]
        t3 --> cx["Codex"]
        t3 --> ag["Antigravity"]
        t3 --> oc["OpenCode"]
        cc --> tc["teamclaude proxy"] --> acc[("Claude Max · Pro<br/>API credit")]
        mcp["MCP: Serena · Context7 · grep"] --- t3
        au{{"agent-usage<br/>rules · hooks · routing · watchdog"}}
    end
    au -.-> cc
    au -.-> cx
    au -.-> ag
    au -.-> oc
```

### 🔄 The handoff rotation

Each provider hands off at its threshold. The rotation follows `config/providers.json`; inside
Antigravity the sibling pool (Gemini ↔ Claude) is tried first.

```mermaid
flowchart LR
    A["Claude Code<br/>Opus 5.5 · 90 %"] --> B["Antigravity<br/>Gemini 4 Neon · 95 %"]
    B --> C["Antigravity<br/>Claude pool · 95 %"]
    C --> D["Codex<br/>GPT-6.2 Sol · 85 %"]
    D --> A
    D -. "all full" .-> E["Claude API credit"]
    E -.-> F["OpenCode free"]
    F -.-> G["OpenCode Go"]
    G -. "hands back once<br/>anything is free" .-> A
```

### 🤝 One handoff, step by step

```mermaid
sequenceDiagram
    participant A as Agent near its limit
    participant U as agent-usage
    participant H as Helper on next provider
    participant T as Same T3 thread
    A->>U: --check (before each commit, or hook warning)
    U-->>A: HANDOFF + who is next
    A->>A: commit · push · continuation prompt
    A->>H: async delegate_task
    A-->>T: ends its turn
    H->>T: t3_thread_wait, then t3_thread_configure (new model)
    H->>T: t3_thread_send (fresh context, the prompt)
    Note over T: next agent continues the work
```

### 🐕 The watchdogs

**Main threads:** a systemd timer.

```mermaid
flowchart LR
    T["⏱️ systemd timer<br/>every 2 min"] --> S{"main thread<br/>stopped?"}
    S -->|"usage limit"| N["switch the same thread<br/>to the next free provider"]
    S -->|"other error"| R["retry once, same provider"] --> R2["then once on the next"] --> O["leave it for the owner"]
```

A cheap helper (Haiku → Gemini Hydrogen → GPT Luna → OpenCode free, never the stopped provider)
does the switch.

**Subagents:** T3 doesn't list them to the timer, so the parent agent is their watchdog.

```mermaid
flowchart LR
    P["parent agent"] --> S{"subagent<br/>stopped?"}
    S -->|"usage limit"| L["agent-usage --route task<br/>--skip its provider"]
    S -->|"other error"| E["same model once,<br/>then the next pick"]
    L --> C["t3_thread_configure<br/>the same child thread"]
    E --> C
    C --> M["t3_thread_send: brief + summary<br/>of progress + continue"]
    M -.->|"context and worktree<br/>carry over"| D(["subagent continues"])
```

After two failed continuations the owner is told.

### 🧭 Task routing

```mermaid
flowchart LR
    Q["agent-usage --route review --not claude"] --> T1{"first tier with<br/>a free provider"}
    T1 --> RR["take turns inside it<br/>(own app last)"] --> M["provider · model · effort"]
```

| Task | First pick (in turns) | Then |
|---|---|---|
| `plan` | Opus 5.5 high · GPT-6.2 Astra | Gemini 4 Carbon |
| `build` | Opus 5.5 · GPT-6.2 Sol · Gemini 4 Neon | |
| `debug` · `review` | GPT-6.2 Astra · Opus 5.5 high · Gemini 4 Carbon | |
| `ui` | Opus 5.5 high · Gemini 4 Carbon | GPT-6.2 Astra |
| `spec` | Fable 5.2 · Gemini 4 Carbon · GPT-6.2 Astra | Opus 5.5 |
| `tests` | DeepSeek V4.1 Flash | Gemini 4 Hydrogen · Sonnet 5.5 · GPT-6.2 Sol |
| `research` | DeepSeek V4.1 Flash | Gemini 4 Hydrogen · GPT-6 Luna, then Haiku 5.5 |
| `visual` | Gemini 4 Hydrogen · GPT-6.1 Terra | Sonnet 5.5 |
| `small` | DeepSeek V4.1 Flash | Haiku 5.5 · GPT-6 Luna · Gemini 4 Hydrogen |

Why each model, plus limits and sources: [MODEL-ROUTES](docs/MODEL-ROUTES.md).

### 📜 The shared rulebook

Written into every agent's rule file (`RULE` in `bin/agent-usage`):

| Rule | In short |
|---|---|
| Project files | Create any missing `CLAUDE.md`, `AGENTS.md`, `GEMINI.md` and `docs/` notes from what the repo shows. |
| New projects | Smallest stack, sketch first, SPEC and milestones, HTML mockup before UI, one milestone per branch and PR. |
| Replies | Needs-you steps first, a tiny summary, heads-ups; a model-history table at the end. |
| Token economy | No play-by-play, short output, narrow reads, warm prompt cache. |
| Model tiers | Subagents by default, spread over Claude, Codex and Antigravity; cheap models for cheap work. |
| Reviews | Ponytail review after every handoff; deep review before every PR; another family reviews. |
| Away mode | Keep building without questions, log each choice; never delete, merge to main, deploy or spend. |
| Handoff | `agent-usage --check` before each commit; switch the same thread when it says HANDOFF. |

<details>
<summary>🗺️ <b>The full setup map</b> (one picture of everything)</summary>

![How the T3 Code setup works](docs/setup-map.png)

</details>

## 🚀 Install

```bash
git clone https://github.com/klxpt/T3-Setup.git ~/Projects/T3-Setup
cd ~/Projects/T3-Setup
bash install.sh --no-login   # everything except grok; omit --no-login for login prompts
bash check.sh
```

Install only what you want: `bash install.sh --no-login t3code codex serena ponytail agent-usage`.

| Component | Sets up |
|---|---|
| `t3code` | T3 Code, its systemd user service and the provider PATH drop-in |
| `teamclaude` | Claude account pool proxy, service and watchdog, `claude` alias |
| `claude-default` · `claude-max` · `claude-pro` | The three Claude Code folders (`~/.claude*`) |
| `codex` | Codex with the handoff hook |
| `antigravity` | Antigravity (`agy`) and its plugin settings |
| `opencode` | OpenCode 2.x (`--opencode-go` seeds the Go handoff model) |
| `serena` | MCP bundle: Serena, Context7, grep (installs `uv`) |
| `ponytail` | Ponytail plugin in every agent |
| `agent-usage` | Usage CLI, global rules, hooks and the limit watchdog timer |
| `grok` | Grok Build, opt-in and off (needs a paid xAI plan) |

## ☁️ VPS setup in 7 steps

```mermaid
flowchart LR
    s1["1 · OCI VM"] --> s2["2 · dev account"] --> s3["3 · Ubuntu prep"] --> s4["4 · install.sh"] --> s5["5 · sign-ins"] --> s6["6 · T3 Connect"] --> s7["7 · check.sh"]
```

Full walkthrough with every command: [VPS-SETUP](docs/VPS-SETUP.md).

<details>
<summary><b>1 · Create an Oracle Cloud VM</b></summary>

- Make a dedicated key: `ssh-keygen -t ed25519 -a 64 -f ~/.ssh/t3-vps`.
- VCN with a public subnet; SSH (TCP 22) open **only to your IP `/32`**.
- Ubuntu 24.04 ARM, `VM.Standard.A1.Flex`: 2 OCPU / 12 GB (4 / 24 only if the console says it's free).
- Boot volume up to 200 GB (the Always Free allowance).

</details>

<details>
<summary><b>2 · Create the development account</b></summary>

```bash
sudo adduser dev && sudo usermod -aG sudo dev
sudo install -d -m 700 -o dev -g dev /home/dev/.ssh
sudo install -m 600 -o dev -g dev ~/.ssh/authorized_keys /home/dev/.ssh/authorized_keys
sudo loginctl enable-linger dev   # services keep running after logout
```

Keep OCI's iptables rules; don't add UFW on top. No public app port is needed.

</details>

<details>
<summary><b>3 · Prepare Ubuntu</b></summary>

- `apt upgrade`, `unattended-upgrades`, a 4 GiB swapfile if none.
- Node.js 24 with `npm config set prefix ~/.npm-global`; `uv` for Serena.
- Git identity and `gh auth login`; Docker only if your projects need it.

</details>

<details>
<summary><b>4 · Install the components</b></summary>

`git clone` this repo, then `bash install.sh --no-login` (or a subset) and `. ~/.profile`.

</details>

<details>
<summary><b>5 · Sign in to each provider</b></summary>

| Provider | Sign-in |
|---|---|
| Claude Code | `CLAUDE_CONFIG_DIR=~/.claude-max claude`, then `/login` (same for `.claude`, `.claude-pro`) |
| teamclaude | `teamclaude login --long-lived --name max` per account; `--api` for the API credit |
| Codex | `codex login --device-auth`, then trust the hooks in `/hooks` |
| Antigravity | `agy` (Google sign-in) |
| OpenCode | `opencode auth login` (free models, or paste the OpenCode Go key) |
| Context7 | Optional API key header in T3 **Settings → MCP servers** |

</details>

<details>
<summary><b>6 · Reach T3 Code remotely</b></summary>

```bash
t3 up --connect --no-lan --headless
t3 connect status
```

Open the printed URL, enter the code, then pick the machine in the desktop app,
[app.t3.codes](https://app.t3.codes) or the mobile app.

</details>

<details>
<summary><b>7 · Check the rebuild</b></summary>

`bash check.sh` and `agent-usage`, then open a T3 thread with each provider and confirm it
answers and sees its MCPs. Logins, threads and pairing never leave the original host.

</details>

## ⌨️ Everyday commands

| Command | Does |
|---|---|
| `agent-usage` | Every provider's usage and who takes over |
| `agent-usage --check <name>` | `OK`, or `HANDOFF` with the steps (agents run it before commits) |
| `agent-usage --route <task> [--me <name>] [--not <family>] [--skip <provider>]` | The model for a helper or reviewer |
| `agent-usage --watchdog [--dry-run]` | Rescue threads stopped on a usage limit (runs on a timer) |
| `agent-usage --install` | Rewrite every agent's global rules from `RULE` |
| `agent-usage --self-test` | Check the rotation and routing rules |
| `teamclaude status` | Claude accounts, their limits and login dates |
| `AGENT_USAGE_FORCE=codex agent-usage --check codex` | Test a handoff without a real limit (comma list; `api` = credit used up) |

## ➕ Adding a provider

1. Install its CLI, sign in, add ponytail if it has plugins, and enable it in T3 Code.
2. Add an entry to `~/.config/agent-usage/providers.json` and to `config/providers.json`:

   ```json
   {
     "name": "opencode",
     "app": "OpenCode",
     "usage": {"type": "none"},
     "t3": {"instanceId": "opencode", "model": "opencode/big-pickle", "options": {}},
     "rules": ["~/.config/opencode/AGENTS.md"]
   }
   ```

3. Run `agent-usage --install` and `bash check.sh`.

<details>
<summary>Entry fields</summary>

| Field | Meaning |
|---|---|
| position in the list | Its place in the rotation |
| `usage.type` | `teamclaude`, `codex-log`, `agy` (+ `pool`) or `none` (unknown counts as free). New readers go in `USAGE_READERS`. |
| `threshold` | Handoff point, default `0.95` |
| `last_resort` | After the API credit; hands back as soon as anything is free |
| `deep_review` | Whoever takes over deep-reviews its work (for weaker models) |
| `enabled` | `false` keeps it out of the rotation |
| `owner_choice_model` · `model_lookup` | A model only for owner-chosen work; where the app records its model |

</details>

## 🗂️ Repository

```text
bin/agent-usage        usage, handoffs, routing, watchdog and the global rule template
config/                providers, T3 settings, Claude/Codex/Antigravity/OpenCode/teamclaude templates
systemd/               teamclaude + watchdog, agent-usage watchdog timer, T3 unit and PATH drop-in
install.sh · check.sh  installer (additive, rerunnable) and installed-component checks
tests/setup.py         config merge regression tests
docs/                  spec, VPS guide, model routes, OpenCode Go research, handover notes
```

## ⚠️ Good to know

- If teamclaude stops, every Claude session stops with it; its watchdog restarts it within a minute.
- Codex usage comes from its last session log, so it can lag after a quiet spell.
- Antigravity has no hooks: it checks usage only before commits, as its rules say.
- Credentials, accounts and sessions stay on each machine; nothing secret lives in this repo.

## 📚 Docs

| Doc | For |
|---|---|
| [VPS-SETUP](docs/VPS-SETUP.md) | Rebuilding the server, command by command |
| [MODEL-ROUTES](docs/MODEL-ROUTES.md) | Which model does which task, and why |
| [OPENCODE-GO](docs/OPENCODE-GO.md) | OpenCode Go models, limits and picks |
| [SPEC](docs/SPEC.md) · [HANDOVER](docs/HANDOVER.md) · [PROGRESS](docs/PROGRESS.md) | Scope, current state, decisions |
| [RESTART](docs/RESTART.md) · [MEMORY](docs/MEMORY.md) | Restarting services; gotchas |
