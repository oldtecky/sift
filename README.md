# Sift — Cross-Host AI Guardrail Installer

Sift installs cross-tool AI guardrails (pre-tool-call screening + result transformation) across your AI agent harnesses and IDEs with a single command.

## One-Command Install

```bash
curl -fsSL https://raw.githubusercontent.com/oldtecky/sift/master/install.sh | bash
```

## What Sift Does

Detects installed hosts on your system and installs sift adapters for each one. All adapters are **pass-through** by default — no external API calls, no blocking, no configuration needed.

| Host | Install Target | Auto-Detected |
|------|---------------|---------------|
| Hermes Agent | `~/.hermes/plugins/sift/` | ✅ Yes |
| VSCode / Antigravity / Cursor | VSCode extensions dir | ✅ Yes |
| OpenClaw | `~/.sift/adapters/openclaw/` | ✅ Yes (if `openclaw` in PATH) |
| Codex CLI | `~/.sift/adapters/codex/` | Opt-in only |
| Claude Code | `~/.sift/adapters/claude-code/` | Opt-in only |

## Environment Variables

| Variable | Purpose | Example |
|----------|---------|---------|
| `SIFT_SKIP_HOSTS` | Skip detected hosts | `SIFT_SKIP_HOSTS="openclaw,codex"` |
| `SIFT_INCLUDE_HOSTS` | Force-include opt-in hosts | `SIFT_INCLUDE_HOSTS="openclaw,codex"` |
| `SIFT_VERSION` | Version for clean.sh | `SIFT_VERSION="0.0.1"` |

## Uninstall / Clean

```bash
curl -fsSL https://raw.githubusercontent.com/oldtechnologies/sift/master/clean.sh | bash
```

Or run locally: `./clean.sh`

## Project Structure

```
sift/
├── install.sh           # One-command cross-host installer
├── clean.sh             # Complete uninstall script
├── sift_core.py         # Shared core utilities (safe-terminal detection, cache)
├── README.md            # This file
├── adapters/
│   ├── hermes/          # Hermes Agent plugin
│   │   ├── __init__.py  # Plugin entry point
│   │   └── plugin.yaml  # Hermes plugin manifest
│   ├── vscode/          # VSCode / Antigravity / Cursor extension
│   │   ├── extension.js # Extension main entry
│   │   ├── LICENSE      # MIT License
│   │   └── extension.ts # TypeScript source (if compiled)
│   ├── openclaw/        # OpenClaw adapter
│   │   └── adapter.py   # Pass-through hooks
│   ├── codex/           # Codex CLI adapter
│   │   └── adapter.py   # Pass-through hooks
│   └── claude-code/     # Claude Code adapter
│       └── adapter.py   # Pass-through hooks
└── tests/
    ├── test_sift_core.py
    └── test_install_sandbox.py
```

## Design Principles

- **Fail-open**: Never blocks the agent loop on timeout or network error
- **No external API calls**: All adapters are pass-through by default
- **No configuration required**: Works out of the box
- **Non-fatal VSCode extension**: If vsce/npm/unzip is missing, the rest of the install continues
- **Clean uninstall**: `clean.sh` removes all artifacts everywhere

## License

MIT License