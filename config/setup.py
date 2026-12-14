"""Add the selected setup defaults without replacing existing configuration values."""

from copy import deepcopy
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile
import tomllib

HOME = Path.home()
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config")
TEMPLATES = Path(__file__).parent
AGENT = HOME / (".local/bin/agent-usage.cmd" if os.name == "nt" else ".local/bin/agent-usage")


def _agent_path():
    if os.name == "nt" and AGENT == HOME / ".local/bin/agent-usage":
        return HOME / ".local/bin/agent-usage.cmd"
    return AGENT


def _quote_cmd(arg):
    return subprocess.list2cmdline([str(arg)]) if os.name == "nt" else shlex.quote(str(arg))

PROVIDERS = {
    "claudeAgent": "claude-max",
    "claude_pro": "claude-pro",
    "codex": "codex",
    "antigravity": "antigravity",
    "opencode": "opencode",
    "cursor": "grok",
}


def read(path):
    if path.exists() or path.is_symlink():
        return json.loads(path.read_text())
    return {}


def template(name):
    return read(TEMPLATES / name)


def save(path, old, new):
    if old == new and path.exists():
        return
    write(path, json.dumps(new, indent=2) + "\n")


def write(path, contents):
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write(contents)
        except BaseException:
            file.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        temporary.replace(path)  # after close: Windows can't replace an open file
    finally:
        temporary.unlink(missing_ok=True)


def defaults(config, additions):
    for key, value in additions.items():
        current = config.setdefault(key, value)
        if isinstance(current, dict) and isinstance(value, dict) and current is not value:
            defaults(current, value)


def hook(config, command, group):
    entries = config.setdefault("hooks", {}).setdefault("PostToolUse", [])
    # Windows writes agent-usage.cmd, possibly quoted; match that spelling too.
    pattern = command.replace("agent-usage", r'agent-usage(?:\.cmd)?["\\]*')
    if not any(re.search(pattern, item.get("command", "")) for entry in entries for item in entry["hooks"]):
        entries.append(group)


def t3(action, base_dir, parts):
    path = Path(base_dir) / "userdata/settings.json"
    old = read(path)
    config = deepcopy(old)
    setup = template("t3-settings.json")
    if "serena" in parts:
        setup["mcpServers"]["serena"]["transport"]["command"] = shutil.which("uvx")
        config.setdefault("mcpGatewayEnabled", setup["mcpGatewayEnabled"])
        for name, server in setup["mcpServers"].items():
            config.setdefault("mcpServers", {}).setdefault(name, server)
    config_instances = config.setdefault("providerInstances", {})
    for name, instance in setup["providerInstances"].items():
        if PROVIDERS[name] not in parts:
            continue
        binary = {"opencode": "opencode", "cursor": "grok"}.get(name)
        found = shutil.which(binary) if binary else None
        if binary:
            if found:
                instance["config"]["binaryPath"] = found
            else:
                instance["config"].pop("binaryPath", None)
        if name not in config_instances:
            config_instances[name] = instance
        elif binary and isinstance(config_instances[name], dict):
            current = config_instances[name].get("config")
            if isinstance(current, dict) and "binaryPath" in current:
                existing_path = current["binaryPath"]
                if not isinstance(existing_path, str) or not existing_path.strip():
                    if found:
                        current["binaryPath"] = found
                    else:
                        del current["binaryPath"]
    favorites = [f for f in setup["favorites"] if PROVIDERS[f["provider"]] in parts]
    if favorites:
        config.setdefault("favorites", favorites)
    instances = config.get("providerInstances") or {}
    enabled = [name for name in ("claudeAgent", "claude_pro", "codex")
               if isinstance(instances.get(name), dict) and instances[name].get("enabled", True)]
    if {"claude-max", "claude-pro", "codex"} & set(parts) and enabled:
        sonnet = setup["defaultModelSelection"]
        luna = setup["codexFallbackModelSelection"]
        target = luna if enabled[0] == "codex" else {**sonnet, "instanceId": enabled[0]}
        current = config.get("defaultModelSelection")
        # Migrate defaults previously written by setup. Keep other provider and effort choices.
        if (not isinstance(current, dict) or current == luna
                or current in (sonnet, {**sonnet, "instanceId": "claude_pro"})
                or (current.get("instanceId"), current.get("model")) == ("codex", "gpt-6-luna")):
            config["defaultModelSelection"] = target
    if "codex" in parts:
        if "favorites" in config:
            config["favorites"] = [favorite for favorite in config["favorites"]
                                   if (favorite.get("provider"), favorite.get("model")) != ("codex", "gpt-6-luna")]
    for instance, retired in setup["providerModelPreferences"].items():
        if instance in config.get("providerInstances", {}):
            preferences = config.get("providerModelPreferences") or {}
            config["providerModelPreferences"] = preferences
            hidden = preferences.setdefault(instance, {"modelOrder": []}).setdefault("hiddenModels", [])
            hidden.extend(model for model in retired["hiddenModels"] if model not in hidden)
    config.setdefault("idleCompaction", setup["idleCompaction"])
    if action == "probe":
        sys.exit(0 if config == old else 3)
    save(path, old, config)


def providers(rules_path, parts):
    path = Path(os.environ.get("AGENT_USAGE_CONFIG") or HOME / ".config/agent-usage/providers.json").expanduser()
    old = read(path)
    config = deepcopy(old)
    setup = template("providers.json")
    config.setdefault("threshold", setup["threshold"])
    providers = config.setdefault("providers", [])
    existing = {p["name"]: p for p in providers}
    for provider in setup["providers"]:
        name = provider["name"]
        if name == "claude":
            dirs = [part for part in ("claude-max", "claude-pro") if part in parts]
            if not dirs:
                continue
            provider["rules"] = [f"~/.{part}/CLAUDE.md" for part in dirs]
            if dirs == ["claude-pro"]:
                provider["t3"]["instanceId"] = "claude_pro"
            if "teamclaude" not in parts:
                provider["usage"] = {"type": "none"}
        elif PROVIDERS.get(provider["t3"]["instanceId"]) not in parts:
            continue
        if name == "opencode" and "opencode-go" not in parts:
            provider["t3"]["model"] = "opencode/deepseek-v4.1-flash-free"
        if name not in existing:
            providers.append(provider)
        elif name == "codex" and existing[name]["t3"].get("model") == "gpt-6-luna":
            target = existing[name]["t3"]
            target["model"] = provider["t3"]["model"]
            target["options"] = {**(target.get("options") or {}), **provider["t3"]["options"]}
        elif name == "antigravity" and (existing[name]["t3"].get("model"),
                                        existing[name]["t3"].get("options")) == (
                "gemini-4-neon", {"thought_level": "medium"}):
            # Migrate the previous managed Gemini route; custom models and efforts stay.
            existing[name]["t3"]["model"] = provider["t3"]["model"]
            existing[name]["t3"]["options"] = provider["t3"]["options"]
        elif name == "claude":
            rules = existing[name].setdefault("rules", [])
            rules.extend(rule for rule in provider["rules"] if rule not in rules)
    save(path, old, config)
    for provider in providers:
        provider["rules"] = [
            rule for rule in provider.get("rules", [])
            if not os.path.lexists(Path(rule).expanduser())
        ]
    save(Path(rules_path), {}, config)


def claude(directory, parts):
    path = HOME / directory / "settings.json"
    old = read(path)
    config = deepcopy(old)
    defaults(config, template("claude-settings.json"))
    if directory == ".claude":
        config.setdefault("theme", "auto")
    else:
        if "teamclaude" in parts:
            config.setdefault("env", {}).setdefault("ANTHROPIC_BASE_URL", "http://localhost:3456")
        if "agent-usage" in parts:
            command = f"{_quote_cmd(_agent_path())} --hook claude"
            hook(config, "agent-usage --hook claude", {"hooks": [
                {"type": "command", "command": command, "timeout": 45}
            ]})
    if directory == ".claude-max" and "ponytail" in parts and (os.name != "nt" or shutil.which("bash")):
        status = _quote_cmd(path.parent / "ponytail-statusline.sh")
        config.setdefault("statusLine", {"type": "command", "command": f"bash {status}"})
    save(path, old, config)


def codex_defaults(action):
    path = Path(os.environ.get("CODEX_HOME") or HOME / ".codex") / "config.toml"
    old = path.read_text() if os.path.lexists(path) else ""
    config = tomllib.loads(old)
    template = tomllib.loads((TEMPLATES / "codex-defaults.toml").read_text())
    missing = {key: value for key, value in template.items() if key not in config}
    retired = config.get("model") == "gpt-6-luna"
    if action == "probe":
        sys.exit(0 if not missing and not retired else 3)
    if retired:
        # Match the previous installer defaults while preserving comments and other tables.
        old = re.sub(r'^([ \t]*model[ \t]*=[ \t]*)"gpt-6-luna"', r'\g<1>"gpt-5.6-luna"', old, count=1, flags=re.M)
        if tomllib.loads(old).get("model") != template["model"]:
            sys.exit("Set the top-level Codex model to gpt-5.6-luna and rerun setup.")
    if missing or retired:
        # Top-level keys must come before any existing TOML tables.
        prefix = "".join(f"{key} = {json.dumps(value)}\n" for key, value in missing.items())
        write(path, prefix + ("\n" if prefix and old else "") + old)


def codex():
    path = Path(os.environ.get("CODEX_HOME") or HOME / ".codex") / "hooks.json"
    old = read(path)
    config = deepcopy(old)
    group = template("codex-hooks.json")["hooks"]["PostToolUse"][0]
    group["hooks"][0]["command"] = f"{_quote_cmd(_agent_path())} --hook codex"
    hook(config, "agent-usage --hook codex", group)
    save(path, old, config)


def teamclaude():
    alternate = Path(os.environ.get("TEAMROUTER_CONFIG") or CONFIG / "teamrouter.json")
    path = Path(os.environ.get("TEAMCLAUDE_CONFIG") or alternate)
    if os.path.lexists(path) or os.path.lexists(CONFIG / "teamclaude.json"):
        return
    # Match the CLI's fresh install path.
    if not (os.environ.get("TEAMCLAUDE_CONFIG") or os.environ.get("TEAMROUTER_CONFIG")):
        path = CONFIG / "teamclaude.json"
    setup = template("teamclaude.json")
    setup["proxy"]["apiKey"] = "tc-" + secrets.token_urlsafe(24)
    save(path, {}, setup)


def opencode():
    directory = CONFIG / "opencode"
    paths = [directory / f"opencode.{ext}" for ext in ("json", "jsonc")]
    existing = [path for path in paths if os.path.lexists(path)]
    if not existing:
        save(paths[1], {}, template("opencode.jsonc"))
    elif not any("@dietrichgebert/ponytail" in path.read_text() for path in existing):
        subprocess.run(["opencode", "plugin", "add", "@dietrichgebert/ponytail"], cwd=HOME, check=True)


def antigravity():
    path = HOME / ".gemini/config/config.json"
    old = read(path)
    config = deepcopy(old)
    defaults(config, template("antigravity.json"))
    save(path, old, config)


if __name__ == "__main__":
    action, *args = sys.argv[1:]
    if action in ("claude", "providers"):
        {"claude": claude, "providers": providers}[action](args[0], args[1:])
    elif action == "t3":
        t3(args[0], args[1], args[2:])
    elif action == "codex-defaults":
        codex_defaults(args[0])
    else:
        {"codex": codex, "teamclaude": teamclaude, "opencode": opencode, "antigravity": antigravity}[action]()
