# Sift — Cross-Host AI Guardrail Installer

Sift installs cross-tool AI guardrails (pre-tool-call screening + result transformation) across your AI agent harnesses and IDEs with a single command. Zero configuration, no external API calls, fail-open by design.

---

## One-Command Install

```bash
curl -fsSL https://raw.githubusercontent.com/oldtecky/sift/master/install.sh | bash
```

What this does:

1. Detects which AI hosts are installed on your system (Hermes, VSCode forks, OpenClaw, Codex CLI, Claude Code)
2. Installs sift adapters for each detected host
3. Enables the Hermes plugin if Hermes is present
4. Builds and installs the VSCode extension (.vsix) into Antigravity IDE / VSCode / Cursor

---

## What Sift Does

Sift installs **pass-through adapters** for each AI host. By default, adapters allow all tool calls and return results unchanged — they're "fail-open" so they never block your agent loop.

Each host gets:

| Host | Install Target | Auto-Detected | Hooks Provided |
|------|---------------|---------------|----------------|
| Hermes Agent | `~/.hermes/plugins/sift/` | ✅ Yes | `pre_tool_call`, `transform_tool_result` |
| VSCode / Antigravity / Cursor | VSCode extensions dir | ✅ Yes | Extension presence (`sift.helloWorld` command) |
| OpenClaw | `~/.sift/adapters/openclaw/` | ✅ Yes (if `openclaw` in PATH) | `on_tool_start`, `on_tool_result` |
| Codex CLI | `~/.sift/adapters/codex/` | ✅ Yes (if `codex` in PATH) | `before_tool_call`, `after_tool_call` |
| Claude Code | `~/.sift/adapters/claude-code/` | ✅ Yes (if `claude` or `claude-code` in PATH) | `pre_tool_use`, `post_tool_use` |

---

## Environment Variables

| Variable | Purpose | Example |
|----------|---------|---------|
| `SIFT_SKIP_HOSTS` | Comma-separated hosts to skip (even if detected) | `SIFT_SKIP_HOSTS="openclaw,codex"` |
| `SIFT_INCLUDE_HOSTS` | Retained for backwards compatibility (all hosts auto-detected) | N/A |
| `SIFT_VERSION` | Version tag used by `clean.sh` for extension directory naming | `SIFT_VERSION="0.0.1"` |

### Skip Hosts Example

Skip OpenClaw and Codex even if they're detected:

```bash
SIFT_SKIP_HOSTS="openclaw,codex" ./install.sh
```

Or via `curl | bash`:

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

- `~/.sift/` — all adapter files and install log
- `~/.hermes/plugins/sift/` — Hermes plugin
- `~/.antigravity-ide/extensions/oldtecky.sift-<VERSION>-universal/` — VSCode extension
- `OPENROUTER_API_KEY` lines from `~/.bashrc` and `~/.zshrc` (with `.bak` backup)
- Disables the sift plugin in Hermes (if enabled)

---

## Project Structure

```
sift/
├── install.sh           # One-command cross-host installer
├── clean.sh             # Complete uninstall script
├── sift_core.py         # Shared core utilities (safe-terminal detection, cache)
├── README.md            # This file
├── adapters/
│   ├── hermes/          # Hermes Agent plugin
│   │   ├── __init__.py  # Plugin entry point (pre_tool_call, transform_tool_result)
│   │   └── plugin.yaml  # Hermes plugin manifest
│   ├── vscode/          # VSCode / Antigravity / Cursor extension
│   │   ├── extension.js # Extension main entry (activates on startup)
│   │   ├── extension.ts # TypeScript source (if compiled)
│   │   ├── LICENSE      # MIT License
│   │   └── package.json # VSCode extension manifest
│   ├── openclaw/        # OpenClaw adapter
│   │   └── adapter.py   # Pass-through hooks (on_tool_start, on_tool_result)
│   ├── codex/           # Codex CLI adapter
│   │   └── adapter.py   # Pass-through hooks (before_tool_call, after_tool_call)
│   └── claude-code/     # Claude Code adapter
│       └── adapter.py   # Pass-through hooks (pre_tool_use, post_tool_use)
└── tests/
    ├── test_sift_core.py        # Unit tests (20 tests)
    └── test_install_sandbox.py  # Sandbox install tests (11 tests)
```

---

## Design Principles

| Principle | How It's Applied |
|-----------|-----------------|
| **Fail-open** | Adapters return `None`/`null` by default, allowing all tool calls. If sift_core is unavailable, everything still works. |
| **No external API calls** | No network requests are made by adapters. No API keys required. |
| **No configuration required** | Works out of the box — detect, install, done. |
| **Non-fatal VSCode extension** | If `npm`, `vsce`, or `unzip` is missing, the rest of the install continues and reports the failure. |
| **Clean uninstall** | `clean.sh` removes every artifact — no leftovers. |

---

## How Adapters Work

### Hermes Agent Plugin

Registers two hooks:

- `pre_tool_call(tool_name, args)` — called before each tool call. Returns `None` to allow all calls.
- `transform_tool_result(tool_name, args, result)` — called after each tool result. Returns `None` to leave output unchanged.

### VSCode Extension

- Activates on `onStartupFinished`
- Registers `sift.helloWorld` command that shows "Sift extension is active"
- Logs `[sift] activated` to the console
- Pass-through — does not modify editor behavior

### OpenClaw Adapter

- `on_tool_start(tool_name, args)` — returns `None` to allow all tool calls
- `on_tool_result(tool_name, result)` — returns `result` unchanged

### Codex CLI Adapter

- `before_tool_call(tool_name, args)` — returns `None` to allow all calls
- `after_tool_call(tool_name, result)` — returns `result` unchanged

### Claude Code Adapter

- `pre_tool_use(tool_name, args)` — returns `None` to allow all calls
- `post_tool_use(tool_name, result)` — returns `result` unchanged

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
# Select: /Users/mac/.sift/adapters/vscode/sift.vsix
```

### "python3 not found"

Sift requires Python 3. Install it:

- macOS: `brew install python`
- Linux: `sudo apt install python3 python3-pip`

### "httpx install failed"

httpx is optional. Sift fails open without it. Install manually:

```bash
pip3 install httpx
```

### Skip hosts you don't need

```bash
SIFT_SKIP_HOSTS="openclaw,codex,claude" ./install.sh
```

---

## Development

### Run Unit Tests

```bash
python3 test_sift_core.py
```

### Run Sandbox Tests

```bash
python3 test_install_sandbox.py
```

### Add a New Host Adapter

1. Create `adapters/<host>/adapter.py` with pass-through functions
2. Add detection logic in `detect_hosts()` in `install.sh`
3. Add an `install_<host>()` function in `install.sh`
4. Add a case in `host_label()` and `host_key_for_label()`
5. Add a `run_choice()` case for the installation menu
6. Add tests in `test_install_sandbox.py`
7. Update this README

---

## License

MIT License

Copyright (c) Old Technologies

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software.