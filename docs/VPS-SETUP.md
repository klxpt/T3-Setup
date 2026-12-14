# Rebuild the T3 Code VPS

## 1. Create an Oracle Cloud VM

On your workstation, create a dedicated SSH key and keep its private half there.

```bash
ssh-keygen -t ed25519 -a 64 -f ~/.ssh/t3-vps -C t3-vps
cat ~/.ssh/t3-vps.pub
```

1. [Sign up for OCI Free Tier](https://www.oracle.com/cloud/free/) and complete verification. Choose the home region carefully because Always Free compute and storage apply there.
2. In **Networking → Virtual Cloud Networks**, create a VCN with internet connectivity and a public subnet. Ensure its route table sends `0.0.0.0/0` to an Internet Gateway. In that subnet’s security list, use a **stateful TCP ingress** rule for port 22, source your workstation public IPv4 address with `/32`. If a default rule opens SSH to everyone, narrow it. Keep outbound DNS and HTTPS available, including UDP 7844 and TCP 7844 for the Cloudflare relay if you restrict egress.
3. In **Compute → Instances → Create instance**, choose **Canonical Ubuntu 24.04 LTS** on ARM, **VM.Standard.A1.Flex**, the public subnet and a public IP. Upload the `.pub` file from above. Request **4 OCPUs / 24 GB** only if the tenancy explicitly shows it fits the free allocation. Oracle’s current Always Free page lists **2 OCPUs / 12 GB** for A1, so use that for a new free tenancy unless the console confirms the larger allowance. Verify capacity and cost before creating the instance.
4. Set a **200 GB boot volume** if this is the only volume using your 200 GB Always Free block storage allowance. Use **100 GB** if you want to reserve capacity for another volume. Leave volume performance at its eligible default. Note the public IP shown after creation.

[Oracle Always Free limits](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm) · [OCI instance setup](https://docs.oracle.com/en-us/iaas/Content/Compute/tutorials/first-linux-instance/overview.htm) · [Cloudflare Tunnel firewall ports](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/configure-tunnels/tunnel-with-firewall/)

## 2. Create the development account

On your workstation, substitute the VM’s public IP.

```bash
VPS=YOUR_VPS_PUBLIC_IP
ssh -i ~/.ssh/t3-vps "ubuntu@$VPS"
```

In that SSH session, give `dev` a local password for sudo and copy the existing authorized public key.

```bash
sudo adduser dev
sudo usermod -aG sudo dev
sudo install -d -m 700 -o dev -g dev /home/dev/.ssh
sudo install -m 600 -o dev -g dev ~/.ssh/authorized_keys /home/dev/.ssh/authorized_keys
sudo loginctl enable-linger dev
sudo systemctl set-property user.slice CPUWeight=10
sudo iptables -S INPUT
sudo ufw status
```

Keep the first session open and verify the second session from your workstation.

```bash
ssh -i ~/.ssh/t3-vps "dev@$VPS"
sudo -v
loginctl show-user dev -p Linger
```

OCI’s Ubuntu image includes iptables rules for SSH and access to OCI services. Keep those rules and avoid enabling UFW on top of them. With SSH already working and OCI ingress limited to your address, leave the guest firewall unchanged. If you have enabled UFW on a custom image, check `sudo ufw status numbered` and allow `22/tcp` from your workstation before tightening rules. Neither T3 Connect nor TeamClaude requires a public application port. [Oracle guidance on image firewall rules](https://docs.oracle.com/en-us/iaas/Content/Compute/References/bestpracticescompute.htm)

## 3. Prepare Ubuntu as dev

```bash
sudo apt update
sudo apt upgrade -y
sudo apt install -y ca-certificates curl git gh python3 unattended-upgrades
sudo dpkg-reconfigure --priority=low unattended-upgrades
systemctl list-timers 'apt-daily*'
lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINTS
df -h /
swapon --show
```

Optional: cap the RAM-backed `/tmp` at 6 GiB so agent temp files cannot crowd out memory (the watchdog warns at 70% of whatever size `/tmp` has). Now: `sudo mount -o remount,size=6G /tmp` (a remount keeps the other options). To keep it, amend whatever already mounts `/tmp` and keep its other options: if `/etc/fstab` has a `/tmp` line, add `size=6G` to it; otherwise copy the current `Options=` line from `systemctl cat tmp.mount` into `sudo systemctl edit tmp.mount` under `[Mount]` and change only `size=` (a drop-in `Options=` replaces the whole value).

If the root filesystem is smaller than the boot disk, follow [OCI’s boot volume expansion guide](https://docs.oracle.com/en-us/iaas/Content/Block/Tasks/resizingavolume.htm) for your partition layout. If there is no swap, add the 4 GiB swapfile used on the current server.

```bash
if [ -z "$(swapon --noheadings --show)" ] && [ ! -e /swapfile ]; then
  sudo fallocate -l 4G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile
  sudo swapon /swapfile
fi
if swapon --noheadings --show=NAME | grep -Fxq /swapfile; then
  grep -Eq '^/swapfile[[:space:]]' /etc/fstab ||
    echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
fi
swapon --show
```

Install Node.js for the npm providers and projects. Skip Node and npm if your selected tools don’t use them.

```bash
curl -fsSLo /tmp/t3-node-setup.sh https://deb.nodesource.com/setup_24.x
sudo bash /tmp/t3-node-setup.sh
sudo apt install -y nodejs
npm config set prefix "$HOME/.npm-global"
export PATH="$HOME/.local/bin:$HOME/.npm-global/bin:$HOME/.opencode/bin:$HOME/.grok/bin:$PATH"
node --version
npm --version
```

Optional for Serena or Python projects. The installer will also install uv if you select `serena`.

```bash
curl -fsSL https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
uv --version
uvx --version
```

Set your Git identity and, for GitHub PRs or private repository access, complete the device login.

```bash
git config --global user.name 'YOUR_NAME'
git config --global user.email 'YOUR_GIT_EMAIL'
gh auth login --hostname github.com --git-protocol https --web
gh auth setup-git
gh auth status
```

Optional, for projects that use Docker. Docker group membership grants root-equivalent access.

```bash
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
. /etc/os-release
sudo tee /etc/apt/sources.list.d/docker.sources >/dev/null <<DOCKER
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: ${UBUNTU_CODENAME:-$VERSION_CODENAME}
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
DOCKER
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
sudo usermod -aG docker dev
exit
```

Reconnect as `dev`, then run `docker run --rm hello-world` and `docker compose version`. When running projects, use loopback bindings for ports intended for local use. [Docker Engine installation](https://docs.docker.com/engine/install/ubuntu/)

## 4. Install the selected T3 components

```bash
mkdir -p ~/Projects
git clone https://github.com/klxpt/T3-Setup.git ~/Projects/T3-Setup
cd ~/Projects/T3-Setup
bash install.sh --help
bash install.sh --no-login
. ~/.profile
```

The default includes T3 Code, TeamClaude, all three Claude folders, Codex, Antigravity, OpenCode, Serena/Context7/grep, Ponytail and agent-usage. Grok Build is opt-in. To install a subset on a fresh machine, replace the `bash install.sh --no-login` line. Select companions together to connect them.

```bash
# Example with Codex, MCP, Ponytail and handoff rules.
bash install.sh --no-login t3code codex serena ponytail agent-usage

# Example with direct Claude Pro sign-in.
bash install.sh --no-login t3code claude-pro ponytail agent-usage
```

T3 Code generates its version-specific service and the installer adds its provider PATH. A new PATH drop-in takes effect on the next start. If settings need updating while T3 is running, finish active turns first. Use an independent SSH session during planned downtime to stop T3 and rerun setup. Stopping T3 disconnects T3 Connect and interrupts the agents it hosts.

## 5. Sign in to the providers you installed

**Claude Code.** Run each selected command separately. Type `/login` for the intended account and `/exit` when done. On the existing host, the default folder is standalone and T3’s Claude Max and Pro instances use their named folders.

```bash
CLAUDE_CONFIG_DIR="$HOME/.claude" claude
CLAUDE_CONFIG_DIR="$HOME/.claude-max" claude
CLAUDE_CONFIG_DIR="$HOME/.claude-pro" claude
```

**TeamClaude.** If selected, add each account using its own browser sign-in. TeamClaude generates or stores its local proxy key, account records and TLS material in its config directory. [The template](../config/teamclaude.json) uses a placeholder generated locally on install and starts with an empty account list.

```bash
teamclaude login --long-lived --name max
teamclaude login --long-lived --name pro
teamclaude status
```

If you explicitly want an Anthropic API account as the last resort, run `teamclaude login --api` and enter it at the prompt. Leave billing auto-reload off if you intend to use only included credits. Renew subscription logins before their expiry. Both Claude folders use the loopback proxy when installed alongside TeamClaude.

**Codex.** Use device authentication, then open `/hooks` in Codex and trust the agent-usage and Ponytail hooks you installed. Codex stores trust for the local hook after you approve it.
The installer fills in missing Codex defaults for GPT-5.6 Luna, low effort and Standard speed,
and uses it as the first fallback for main threads. With an enabled Claude profile, new T3
threads prefer Sonnet 5.5 medium and use the profile's built-in Opus advisor. Setup migrates
the previous managed Luna default. A project can override the T3 default, and a prompt can ask the main
thread to keep a different selected model.

```bash
codex login --device-auth
codex login status
codex
```

**Antigravity.** Sign in with Google using the browser flow shown by the CLI. The managed Gemini handoff uses Hydrogen at medium effort. Rerunning the agent-usage and Antigravity setup upgrades the old Neon/medium entry. An explicit custom model or effort is preserved.

```bash
cd "$HOME"
agy
```

**OpenCode.** Free models need no paid subscription. For OpenCode Go, subscribe in the [OpenCode console](https://opencode.ai/console), copy the issued API key, then select **OpenCode Go** in the login picker and paste it at the prompt. Pass `--opencode-go` to the installer to seed the Go handoff model on a fresh install. For an existing installation, set the OpenCode handoff entry in `~/.config/agent-usage/providers.json` to a model available on your account. The default install seeds a free model, whose availability can change.

**Pi (optional).** Install and sign in on the T3 server account. If Pi works in SSH but T3 cannot
find it, set **Settings → Providers → Pi → Binary path** to the absolute path from `command -v pi`
and refresh the provider. A Pi installed with this guide's npm prefix lives under
`~/.npm-global/bin/pi`; expand `~` in the setting. The service can have a different PATH from SSH.
When Pi is ready with the pinned free OpenRouter model, `agent-usage --route small-public`
can select it for shareable helper tasks.

```bash
opencode auth login
opencode models
```

**Grok Build.** Optional and disabled in T3 by default. T3 shows its `cursor` driver as "Grok Build" (Cursor and Grok Build are one account now; the `agent` command is the Grok Build CLI). It needs a **paid** plan: a free account is rejected ("needs a paid plan to run in T3 Code", tested 2026-12-09). With a paid plan, enable the provider in T3 Code Settings, add the account's key as the `CURSOR_API_KEY` environment variable of that provider (or sign in in the browser), and and choose a model in your handoff config if you want it in the rotation.

**Context7.** Optional for higher limits. In T3 **Settings → MCP servers → context7**, add a header named `CONTEXT7_API_KEY` with the value issued by [Context7](https://context7.com). The template has an empty header list. Add the value on each host through T3’s settings.

## 6. Reach T3 Code remotely

The current server runs a systemd user service on loopback with **T3 Connect**, LAN disabled and a T3-managed Cloudflare tunnel. On the new server as `dev`, authorize the same setup.

```bash
t3 up --connect --no-lan --headless
t3 connect status
systemctl --user status t3code --no-pager
```

Open the URL printed by the command on your workstation, enter its short code and sign in to your T3 account. In the desktop app, [app.t3.codes](https://app.t3.codes), or the mobile app, sign in with that account and select the new machine. Wait for `t3 connect status` to report a connected tunnel. Keep sign-in codes and relay credentials local. [T3 remote access](https://t3.codes/docs/remote-access)

## 7. Check the rebuild

```bash
cd ~/Projects/T3-Setup
bash check.sh
agent-usage  # If installed
```

A missing optional component is skipped. Open a T3 thread using each chosen provider and confirm it can answer and see the expected MCPs. If your installation uses different instance or model IDs, inspect `orchestrator_capabilities` in T3 and edit the affected `t3` entries in `~/.config/agent-usage/providers.json`. Account credentials, usage history, threads, project state and device pairing are local to the original host.

The `agent-usage` component also installs `agent-workflow-stats`. Run it on the machine
whose T3 history you want to measure. See [Measuring delegation](../README.md#measuring-delegation)
for local snapshots.
