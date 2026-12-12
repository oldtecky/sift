<p align="center">
  <img src="assets/logo.png" alt="Sift logo" width="128" />
</p>

# Sift — Cross-Host AI Guardrail Installer

Sift installs cross-tool AI guardrails (pre-tool-call screening + result transformation) across your AI agent harnesses and IDEs with a single command. Zero configuration, no external API calls, fail-open by design.

---

## One-Command Install

```bash
curl -fsSL https://raw.githubusercontent.com/oldtecky/sift/master/install.sh | bash
```

What this does:

1. Detects which AI hosts are installed on your system (Hermes, VSCode forks, OpenClaw, Codex CLI, Claude Code)
2. Installs `sift_core.py` to `~/.sift/sift_core.py` and adapters for each detected host
3. Enables the Hermes plugin if Hermes is present
4. Builds and installs the VSCode extension (`.vsix`) into Antigravity IDE / VSCode / Cursor

---

## What Sift Does

Sift installs **pass-through adapters** for each AI host. By default, adapters allow all tool calls and return results unchanged — they're "fail-open" so they never block your agent loop.

Each host gets:

| Host | Install Target | Auto-Detected | Hooks Provided |
|------|---------------|---------------|----------------|
| Hermes Agent | `~/.hermes/plugins/sift/` | ✅ Yes | `pre_tool_call`, `transform_tool_result` |
| VSCode / Antigravity / Cursor | `~/.sift/adapters/vscode/` + IDE extensions dir | ✅ Yes | Extension presence (`sift.helloWorld` command) |
| OpenClaw | `~/.sift/adapters/openclaw/` | ✅ Yes (if `openclaw` in PATH) | `on_tool_start`, `on_tool_result` |
| Codex CLI | `~/.sift/adapters/codex/` | ✅ Yes (if `codex` in PATH) | `before_tool_call`, `after_tool_call` |
| Claude Code | `~/.sift/adapters/claude-code/` | ✅ Yes (if `claude` or `claude-code` in PATH) | `pre_tool_use`, `post_tool_use` |

---

## CLI Commands

### `sift` CLI (Python package)

Install locally with `uv pip install -e .` (or `pip install -e .`), then run:

| Command | Description |
|---------|-------------|
| `sift version` | Print the installed sift version |
| `sift status [--json]` | Show detected hosts and installed adapters |
| `sift doctor [--json]` | Verify Python, download tools, `unzip`, and optional `httpx` |
| `sift check <tool> [args...] [--json]` | Evaluate a tool call locally using `sift_core` fail-open heuristics |

### `install.sh` Options & Environment Variables

| Flag | Env Variable | Purpose | Example |
|------|-------------|---------|---------|
| `--skip <hosts>` | `SIFT_SKIP_HOSTS` | Comma-separated hosts to skip | `./install.sh --skip openclaw,codex` |
| `--only <hosts>` | `SIFT_ONLY_HOSTS` | Install only the listed hosts | `./install.sh --only hermes` |
| `-y, --yes` | — | Non-interactive mode (installs all detected) | `./install.sh --yes` |
| `—` | `SIFT_INCLUDE_HOSTS` | Force-include hosts even if not in PATH | `SIFT_INCLUDE_HOSTS="codex" ./install.sh` |
| `—` | `SIFT_VERSION` | Version tag for extension naming | `SIFT_VERSION="0.0.1" ./clean.sh` |
| `-v, --version` | — | Print installer version and exit | `./install.sh --version` |
| `-h, --help` | — | Print installer help and exit | `./install.sh --help` |

Via `curl | bash`:

```bash
curl -fsSL https://raw.githubusercontent.com/oldtecky/sift/master/install.sh | bash -s -- --skip openclaw,codex
```

---

## Uninstall / Clean

Remove every sift artifact from your system:

```bash
curl -fsSL https://raw.githubusercontent.com/oldtecky/sift/master/clean.sh | bash
```

Or run locally: `./clean.sh`

What `clean.sh` removes:

- `~/.sift/` — all adapter files, `sift_core.py`, and install log
- `~/.hermes/plugins/sift/` — Hermes plugin
- `~/.antigravity-ide/extensions/oldtecky.sift-<VERSION>-universal/` and its `extensions.json` registration
- `OPENROUTER_API_KEY` lines from `~/.bashrc` and `~/.zshrc` (with `.bak` backup)
- Disables the sift plugin in Hermes (if enabled)

---

## Project Structure

```
sift/
├── install.sh                 # One-command cross-host installer
├── clean.sh                   # Complete uninstall script
├── pyproject.toml             # Package metadata & sift CLI entrypoint
├── sift_core.py               # Shared core utilities (safe-terminal, bounded TTL cache, protocol)
├── sift_cli.py                # CLI entrypoint (status, doctor, check, version)
├── README.md                  # This file
├── assets/
│   └── logo.png               # Sift project logo (2048x2048)
├── adapters/
│   ├── hermes/                # Hermes Agent plugin
│   │   ├── __init__.py        # Plugin entry point (pre_tool_call, transform_tool_result)
│   │   └── plugin.yaml        # Hermes plugin manifest
│   ├── vscode/                # VSCode / Antigravity / Cursor extension
│   │   ├── extension.js       # Extension main entry (activates on startup)
│   │   ├── extension.ts       # TypeScript reference source
│   │   ├── icon.png           # 256x256 extension icon for .vsix packaging
│   │   └── LICENSE            # MIT License
│   ├── openclaw/              # OpenClaw adapter
│   │   └── adapter.py         # Pass-through hooks (on_tool_start, on_tool_result)
│   ├── codex/                 # Codex CLI adapter
│   │   └── adapter.py         # Pass-through hooks (before_tool_call, after_tool_call)
│   └── claude-code/           # Claude Code adapter
│       └── adapter.py         # Pass-through hooks (pre_tool_use, post_tool_use)
└── tests/
    ├── __init__.py
    ├── test_sift_core.py      # Core unit tests
    ├── test_sift_cli.py       # CLI unit tests
    ├── test_adapters.py       # Adapter hook unit tests
    └── test_install_sandbox.py # Sandbox install & clean integration tests
```

> Note: `adapters/vscode/package.json` and `sift.vsix` are generated dynamically inside `~/.sift/adapters/vscode/` during `install.sh`.

---

## Design Principles

| Principle | How It's Applied |
|-----------|-----------------|
| **Fail-open** | Adapters return `None`/unchanged results by default. If `sift_core` or `httpx` is unavailable, everything still works. |
| **No external API calls** | No network requests are made by adapters or `sift_core`. No API keys required. |
| **No configuration required** | Works out of the box — detect, install, done. |
| **Non-fatal VSCode extension** | If `npm`, `vsce`, or `unzip` is missing, the rest of the install continues and reports the failure. |
| **Clean uninstall** | `clean.sh` removes every artifact and registration — no leftovers. |

---

## How Adapters Work

### Hermes Agent Plugin

Registers two hooks:

- `pre_tool_call(tool_name, args)` — called before each tool call. Returns `None` to allow all calls.
- `transform_tool_result(tool_name, args, result)` — called after each tool result. Returns `None` to leave output unchanged.

### VSCode Extension

- Activates on `onStartupFinished`
- Registers `sift.helloWorld` command that shows "SIFT extension is active"
- Logs `[sift] activated` to the console
- Pass-through — does not modify editor behavior

### OpenClaw / Codex CLI / Claude Code Adapters

- OpenClaw: `on_tool_start(tool_name, args)` / `on_tool_result(tool_name, result)`
- Codex CLI: `before_tool_call(tool_name, args)` / `after_tool_call(tool_name, result)`
- Claude Code: `pre_tool_use(tool_name, args)` / `post_tool_use(tool_name, result)`

---

## How to Customize Adapters

Each adapter is a simple Python file. To add your own guardrail logic, edit the adapter functions and return non-`None` values:

```python
# Example: block a specific tool
def on_tool_start(tool_name, args):
    if tool_name == "dangerous_command":
        return {"error": "Blocked by sift guardrail"}
    return None  # allow everything else
```

Then reinstall:

```bash
curl -fsSL https://raw.githubusercontent.com/oldtecky/sift/master/install.sh | bash
```

---

## Troubleshooting

### "hermes plugins enable sift failed"

The Hermes plugin files are installed but the gateway couldn't enable it. This usually means Hermes isn't running or the plugin isn't registered in the gateway. Fix:

```bash
hermes gateway restart
hermes plugins enable sift
```

### VSCode extension not showing in Antigravity IDE

VSCode forks need to detect the extension. Ensure:

1. The extension directory exists: `~/.antigravity-ide/extensions/oldtecky.sift-<VERSION>-universal/`
2. `package.json` is at the extension root (not nested)
3. Antigravity IDE is restarted after installation

Or install manually from VSIX:

```bash
# In Antigravity IDE: Extensions panel → ... → Install from VSIX...
# Select: ~/.sift/adapters/vscode/sift.vsix
```

### "python3 not found"

Sift requires Python 3. Install it:

- macOS: `brew install python`
- Linux: `sudo apt install python3 python3-pip`

### "httpx install failed"

`httpx` is optional. Sift fails open without it. Install manually:

```bash
pip3 install httpx
```

---

## Development

### Run All Tests (Unit + Sandbox)

```bash
uv run python -m unittest discover -s tests -v
```

### Add a New Host Adapter

1. Create `adapters/<host>/adapter.py` with pass-through functions
2. Add detection logic in `detect_hosts()` in `install.sh`
3. Add an `install_<host>()` function in `install.sh` (using `install_python_adapter`)
4. Add a case in `host_label()` and `host_key_for_label()`
5. Add a `run_choice()` case for the installation menu
6. Add tests in `tests/test_adapters.py` and `tests/test_install_sandbox.py`
7. Update this README

---

## License

MIT License

Copyright (c) Old Technologies

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, subject to the standard MIT License terms.
