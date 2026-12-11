# sift

Cross-tool AI guardrails for Hermes Agent, OpenClaw, Codex, Claude Code, and VSCode forks.

One command installs everywhere:

```bash
curl -fsSL https://raw.githubusercontent.com/oldtechnologies/sift/main/install.sh | bash
```

## What it does

- **pre_tool_call guardrail** — before high-impact tools (`terminal`, `write_file`, `patch`, `execute_code`), asks Perplexity's `pplx-decider-v1.3` (via OpenRouter Decisions API) for a risk score and prompt-injection probability. Blocks ≥0.80 injection, routes ≥1.65 risk to confirmation, otherwise allows.
- **transform_tool_result filter** — on web/search output >500 chars, checks for agent-targeted prompt instructions; ≥0.80 prepends a warning banner.
- **Fail-open** — timeout, network error, or HTTP 429 lets the call through.
- **Token-efficient** — safe read-only terminal commands (`ls`, `git status`, `cat`, etc.) skip the API; identical calls are cached (5 min TTL).

## Hosts

| Host | Install target |
|------|---------------|
| Hermes Agent | `~/.hermes/plugins/sift/` (Python plugin) |
| VSCode / Antigravity / Cursor | `adapters/vscode/extension.ts` |
| OpenClaw | `adapters/openclaw/adapter.py` |
| Codex CLI | `adapters/codex/adapter.py` |
| Claude Code | `adapters/claude-code/adapter.py` |

## Update / uninstall

- Re-run the curl command to overwrite and update.
- `pip uninstall sift-guard` if installed via pip.
- Delete `~/.sift` and host plugin dirs to remove.

## Config

Set `OPENROUTER_API_KEY` (OpenRouter keys page). Tune via env:
- `SIFT_INJECTION_BLOCK` (default 0.80)
- `SIFT_RISK_APPROVE` (default 1.65)
- `SIFT_CACHE_TTL` (default 300s)
