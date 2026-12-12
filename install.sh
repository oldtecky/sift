#!/usr/bin/env bash
# sift installer — one-command cross-host setup for Old Technologies
# curl -fsSL https://raw.githubusercontent.com/oldtecky/sift/master/install.sh | bash
set -uo pipefail

REPO_RAW="https://raw.githubusercontent.com/oldtecky/sift/master"
INSTALL_DIR="$HOME/.sift"
LOG="$INSTALL_DIR/install.log"
VERSION="0.0.1"

# Resolve directory where this script lives (for local file copies)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# ── helpers ───────────────────────────────────────────────────────

os_detect() {
  case "$(uname -s)" in
    Darwin*) echo "macos" ;;
    Linux*)  echo "linux" ;;
    CYGWIN*|MINGW*|MSYS*) echo "windows" ;;
    *) echo "unknown" ;;
  esac
}

have_cmd() { command -v "$1" >/dev/null 2>&1; }

log()   { echo "[sift] $*"; }
err()   { echo "[sift] ERROR: $*" >&2; }
warn()  { echo "[sift] WARNING: $*" >&2; }

# ── skip-hosts parsing ────────────────────────────────────────────

# Comma-separated list of host keys to exclude from detection.
# Example: SIFT_SKIP_HOSTS="openclaw,codex" ./install.sh
SIFT_SKIP_HOSTS="${SIFT_SKIP_HOSTS:-}"
if [[ -n "$SIFT_SKIP_HOSTS" ]]; then
  IFS=',' read -ra SKIP_ARRAY <<< "$SIFT_SKIP_HOSTS"
else
  SKIP_ARRAY=()
fi

is_skipped() {
  local host="$1"
  [[ ${#SKIP_ARRAY[@]:-0} -eq 0 ]] && return 1
  for s in "${SKIP_ARRAY[@]}"; do
    if [[ "$s" == "$host" ]]; then
      return 0
    fi
  done
  return 1
}

# Section heading — clear visual separation between install steps
heading() {
  echo ""
  echo "══════════════════════════════════════════════════════════════════════════════"
  echo "  $1"
  echo "══════════════════════════════════════════════════════════════════════════════"
}

# Simple progress — newlines instead of \r so they never merge with next log line
progress_start() { echo "[sift] ● $1…"; }
progress_done()  { echo "[sift] ✓ $1 — done"; }
progress_fail()  { echo "[sift] ✗ $1 — FAILED"; }

# ── dependency check ──────────────────────────────────────────────

# python3 is required. httpx is optional — sift_core fails open without it.
# We try to install httpx but never block the install.
ensure_python_deps() {
  heading "Checking Python dependencies"

  if ! have_cmd python3; then
    err "python3 is required but not installed."
    case "$OS" in
      macos) echo "  Install: brew install python" ;;
      linux) echo "  Install: sudo apt install python3 python3-pip" ;;
      windows) echo "  Install: https://python.org or winget/choco" ;;
    esac
    return 1
  fi

  log "python3 found: $(python3 --version 2>&1)"

  if python3 -c "import httpx" 2>/dev/null; then
    progress_done "httpx already available"
    return 0
  fi

  # Try installing httpx (multiple methods, never block)
  if have_cmd pip3; then
    progress_start "installing httpx via pip3"
    if timeout 15 pip3 install --quiet --user httpx 2>>"$LOG" || timeout 15 pip3 install --quiet --break-system-packages httpx 2>>"$LOG"; then
      progress_done "httpx installed"
    else
      progress_fail "pip3 install httpx — see $LOG"
      warn "httpx install failed. sift_core will fail open without it."
    fi
    return 0
  fi

  warn "pip3 not found — cannot install httpx automatically."
  warn "Install manually: pip3 install httpx"
  return 0
}

# ── environment check ──────────────────────────────────────────────
ensure_tools() {
  local missing=0
  if ! have_cmd curl && ! have_cmd wget; then
    err "neither curl nor wget found — required for downloads"
    missing=1
  fi
  if ! have_cmd unzip; then
    err "unzip not found — required for VSCode extension installation"
    missing=1
  fi
  if ! have_cmd python3; then
    err "python3 not found — required for sift_core"
    missing=1
  fi
  return $missing
}

# ── file provisioning ─────────────────────────────────────────────

# Copy a source file: prefer local SCRIPT_DIR copy, fall back to GitHub download.
# Returns 0 on success, 1 on failure.
provide_file() {
  local src_name="$1"
  local dest="$2"
  mkdir -p "$(dirname "$dest")"

  # Try local copy first (when running from project directory)
  if [[ -f "$SCRIPT_DIR/$src_name" ]]; then
    cp "$SCRIPT_DIR/$src_name" "$dest" 2>>"$LOG" && return 0
  fi

  # Fall back to GitHub download
  if have_cmd curl; then
    if curl --connect-timeout 5 --max-time 30 -fsSL "$REPO_RAW/$src_name" -o "$dest" 2>>"$LOG"; then
      return 0
    fi
  elif have_cmd wget; then
    if wget --timeout=5 -q "$REPO_RAW/$src_name" -O "$dest" 2>>"$LOG"; then
      return 0
    fi
  fi

  err "could not fetch $src_name — no curl/wget, network unreachable, or file missing on GitHub"
  return 1
}

# ── host detection ──────────────────────────────────────────────

DETECTED=()

# Comma-separated list of additional hosts to include (opt-in).
# Example: SIFT_INCLUDE_HOSTS="openclaw,codex" ./install.sh
SIFT_INCLUDE_HOSTS="${SIFT_INCLUDE_HOSTS:-}"
if [[ -n "$SIFT_INCLUDE_HOSTS" ]]; then
  IFS=',' read -ra INCLUDE_ARRAY <<< "$SIFT_INCLUDE_HOSTS"
else
  INCLUDE_ARRAY=()
fi

is_included() {
  local host="$1"
  [[ ${#INCLUDE_ARRAY[@]:-0} -eq 0 ]] && return 1
  for s in "${INCLUDE_ARRAY[@]}"; do
    if [[ "$s" == "$host" ]]; then
      return 0
    fi
  done
  return 1
}

detect_hosts() {
  DETECTED=()

  # Hermes: command in PATH OR config file exists (auto-detected)
  if have_cmd hermes || [[ -f "$HOME/.hermes/config.yaml" ]]; then
    if ! is_skipped "hermes"; then DETECTED+=("hermes"); fi
  fi

  # VSCode / forks: command in PATH OR app directory exists (auto-detected)
  if have_cmd code || have_cmd cursor || have_cmd antigravity || [[ -d "$HOME/.antigravity-ide" ]]; then
    if ! is_skipped "vscode"; then DETECTED+=("vscode"); fi
  fi

  # OpenClaw: auto-detect if openclaw command exists on the system
  if have_cmd openclaw; then
    if ! is_skipped "openclaw"; then DETECTED+=("openclaw"); fi
  fi

  # Codex: only included via SIFT_INCLUDE_HOSTS (opt-in)
  if is_included "codex" && have_cmd codex; then
    if ! is_skipped "codex"; then DETECTED+=("codex"); fi
  fi

  # Claude: only included via SIFT_INCLUDE_HOSTS (opt-in)
  if is_included "claude" && ( have_cmd claude || have_cmd claude-code ); then
    if ! is_skipped "claude"; then DETECTED+=("claude"); fi
  fi
}

host_label() {
  case "$1" in
    hermes)   echo "Hermes Agent" ;;
    vscode)   echo "VSCode / Forks (Antigravity, Cursor, etc.)" ;;
    openclaw) echo "OpenClaw" ;;
    codex)    echo "Codex CLI" ;;
    claude)   echo "Claude Code" ;;
    *)        echo "$1" ;;
  esac
}

host_key_for_label() {
  case "$1" in
    "ALL") echo "ALL" ;;
    "VSCode / Forks (Antigravity, Cursor, etc.)") echo "vscode" ;;
    "OpenClaw") echo "openclaw" ;;
    "Claude Code") echo "claude" ;;
    "Codex CLI") echo "codex" ;;
    "QUIT") echo "QUIT" ;;
    *) echo "" ;;
  esac
}

# ── per-host installers ─────────────────────────────────────────

install_hermes() {
  heading "Installing Hermes Agent plugin"
  local target="$HOME/.hermes/plugins/sift"
  rm -rf "$target"
  mkdir -p "$target"

  local files=(
    "adapters/hermes/__init__.py:$target/__init__.py"
    "adapters/hermes/plugin.yaml:$target/plugin.yaml"
    "sift_core.py:$target/sift_core.py"
  )
  local entry
  local count=${#files[@]}
  local i=0
  for entry in "${files[@]}"; do
    local src="${entry%%:*}"
    local dst="${entry##*:}"
    i=$((i+1))
    progress_start "installing Hermes file $i/$count: $src"
    if provide_file "$src" "$dst"; then
      progress_done "installed $src"
    else
      err "failed to install $src — check $LOG for download errors"
      return 1
    fi
  done

  if have_cmd hermes; then
    progress_start "enabling sift plugin in Hermes"
    timeout 10 hermes plugins disable sift 2>/dev/null || true
    if timeout 10 hermes plugins enable sift; then
      progress_done "sift plugin enabled in Hermes"
    else
      warn "hermes plugins enable sift failed — check $LOG"
      warn "Plugin files are installed but not enabled — run: hermes plugins enable sift"
    fi
  else
    warn "hermes command not found — plugin files copied to $target but not enabled"
    warn "Run manually after install: hermes plugins enable sift"
  fi

  log "Hermes plugin installed at $target"
}

install_vscode() {
  heading "Installing VSCode extension adapter"
  local target="$INSTALL_DIR/adapters/vscode"
  mkdir -p "$target"

  if ! provide_file "adapters/vscode/extension.js" "$target/extension.js"; then
    err "failed to install VSCode adapter — check $LOG"
    return 1
  fi

  if ! provide_file "adapters/vscode/LICENSE" "$target/LICENSE"; then
    err "failed to install VSCode LICENSE — check $LOG"
    return 1
  fi

  # Write README.md for VSCode extension
  cat > "$target/README.md" <<'READMEEOF'
# Sift

Cross-tool AI guardrails for Hermes Agent, OpenClaw, Codex, Claude Code, and VSCode forks.

## Features

- Pre-tool call guardrail — screens high-impact tool calls for risk and prompt injection
- Transform tool result — filters web/search results for agent-targeted injections
- Fail-open — never blocks the agent loop on timeout or network error

## Installation

Sift is installed automatically by the sift installer:

```bash
curl -fsSL https://raw.githubusercontent.com/oldtecky/sift/master/install.sh | bash
```

## Usage

The extension is a pass-through adapter — it registers as a VSCode extension presence but does not modify editor behavior. Tool call guardrails are handled by the sift_core module.

## License

MIT
READMEEOF

  # Write package.json for vsce packaging (plain JS, no TypeScript needed)
  cat > "$target/package.json" <<PKGEOF
{
  "name": "sift",
  "displayName": "Sift",
  "description": "Cross-tool AI guardrails for Hermes Agent, OpenClaw, Codex, Claude Code, and VSCode forks.",
  "version": "$VERSION",
  "publisher": "oldtecky",
  "repository": "https://github.com/oldtecky/sift",
  "engines": {
    "vscode": "^1.80.0"
  },
  "activationEvents": [
    "onStartupFinished"
  ],
  "main": "./extension.js",
  "contributes": {
    "commands": []
  }
}
PKGEOF

  # Install vsce and build the extension
  progress_start "installing vsce (VS Code extension manager)"
  if have_cmd vsce; then
    progress_done "vsce already available"
  elif have_cmd npm; then
    NPM_PREFIX="$(npm config get prefix 2>/dev/null || echo "")"
    if [[ -n "$NPM_PREFIX" ]]; then
      export PATH="$NPM_PREFIX/bin:$PATH"
    fi
    if timeout 60 npm install -g vsce --silent 2>>"$LOG" || timeout 60 npm install -g vsce --force --silent 2>>"$LOG"; then
      progress_done "vsce installed"
    else
      progress_fail "vsce install failed — see $LOG"
      warn "VSCode extension will not be auto-installed"
      err "Install manually: npm install -g vsce --force && cd $target && vsce package"
      return 1  # vsce install failure is tracked
    fi
  else
    progress_fail "npm not found — cannot install VSCode extension"
    warn "VSCode extension will not be auto-installed"
    err "Install npm first, then: cd $target && npm install -g vsce && vsce package"
    return 1  # missing npm is tracked
  fi

  # Package as .vsix (no TypeScript compilation needed for plain JS)
  progress_start "building sift VSCode extension (.vsix)"
  if (cd "$target" && timeout 120 vsce package --out "$target/sift.vsix" 2>>"$LOG"); then
    progress_done "sift.vsix built"
  else
    progress_fail "vsce package failed — see $LOG"
    warn "VSCode extension build skipped"
    err "Try manually: cd $target && vsce package"
    return 1  # vsce package failure is tracked
  fi

  # Install into Antigravity IDE (VS Code fork extensions dir)
  local antigravity_ext_dir="$HOME/.antigravity-ide/extensions"
  if [[ -d "$HOME/.antigravity-ide" ]]; then
    progress_start "installing sift into Antigravity IDE"

    # VS Code forks expect directory naming: publisher.name-version-targetPlatform
    # and registration in extensions.json with UUIDs
    local ext_dir_name="oldtecky.sift-${VERSION}-universal"
    local ext_install_dir="$antigravity_ext_dir/$ext_dir_name"
    rm -rf "$ext_install_dir"
    mkdir -p "$ext_install_dir"

    if cd "$ext_install_dir" && unzip -o "$target/sift.vsix" -d "$ext_install_dir" 2>>"$LOG"; then
      # Move extension/ contents up to the extension root (VSCode forks expect package.json at root)
      if [[ -d "$ext_install_dir/extension" ]]; then
        mv "$ext_install_dir/extension/"* "$ext_install_dir/" 2>>"$LOG"
        rmdir "$ext_install_dir/extension" 2>/dev/null || true
      fi

      # Generate UUIDs for extension registration
      local ext_uuid publisher_uuid
      ext_uuid=$(python3 -c "import uuid; print(str(uuid.uuid4()))" 2>/dev/null || python3 -c "import sys; sys.stdout.write('11111111-1111-1111-1111-111111111111')")
      publisher_uuid=$(python3 -c "import uuid; print(str(uuid.uuid4()))" 2>/dev/null || python3 -c "import sys; sys.stdout.write('22222222-2222-2222-2222-222222222222')")

      # Add entry to extensions.json
      local ext_json="$antigravity_ext_dir/extensions.json"
      local now_ts
      now_ts=$(date +%s)000

      if [[ -f "$ext_json" ]]; then
        # Use Python to properly append to the JSON array
        python3 -c "
import json, sys
path = '$ext_json'
with open(path) as f:
    data = json.load(f)
new_entry = {
    'identifier': {'id': 'oldtecky.sift', 'uuid': '$ext_uuid'},
    'version': '$VERSION',
    'location': {
        '\$mid': 1,
        'path': '$ext_install_dir',
        'scheme': 'file'
    },
    'relativeLocation': '$ext_dir_name',
    'metadata': {
        'installedTimestamp': $now_ts,
        'pinned': False,
        'source': 'gallery',
        'id': '$ext_uuid',
        'publisherId': '$publisher_uuid',
        'publisherDisplayName': 'oldtecky',
        'targetPlatform': 'universal',
        'updated': False,
        'private': False,
        'isPreReleaseVersion': False,
        'hasPreReleaseVersion': False
    }
}
data.append(new_entry)
with open(path, 'w') as f:
    json.dump(data, f, indent=2)
" 2>>"$LOG"
        progress_done "sift installed in Antigravity IDE"
      else
        progress_fail "extensions.json not found"
        err "Extensions not registered — Antigravity IDE may not detect sift"
        return 0  # non-fatal
      fi
    else
      progress_fail "unzip failed — see $LOG"
      err "Copy $target/sift.vsix to $antigravity_ext_dir/ manually"
      return 1  # unzip failure is tracked
    fi
  else
    warn "Antigravity IDE not found at ~/.antigravity-ide — .vsix saved at $target/sift.vsix"
    log "Install manually: extract sift.vsix into ~/.antigravity-ide/extensions/oldtecky.sift-${VERSION}-universal/"
    return 0  # no Antigravity IDE — not a failure, .vsix is available
  fi

  log "VSCode extension adapter installed at $target"
}

install_openclaw() {
  heading "Installing OpenClaw adapter"
  local target="$INSTALL_DIR/adapters/openclaw"
  rm -rf "$target"
  mkdir -p "$target"
  if ! provide_file "sift_core.py" "$target/sift_core.py"; then
    err "failed to install sift_core.py for OpenClaw — check $LOG"
    return 1
  fi
  if ! provide_file "adapters/openclaw/adapter.py" "$target/adapter.py"; then
    err "failed to install OpenClaw adapter.py — check $LOG"
    return 1
  fi
  log "OpenClaw adapter files installed at $target — wire adapter.on_tool_start / on_tool_result into OpenClaw hooks"
}

install_codex() {
  heading "Installing Codex CLI adapter"
  local target="$INSTALL_DIR/adapters/codex"
  rm -rf "$target"
  mkdir -p "$target"
  if ! provide_file "sift_core.py" "$target/sift_core.py"; then
    err "failed to install sift_core.py for Codex — check $LOG"
    return 1
  fi
  if ! provide_file "adapters/codex/adapter.py" "$target/adapter.py"; then
    err "failed to install Codex adapter.py — check $LOG"
    return 1
  fi
  log "Codex adapter files installed at $target — wire adapter.before_tool_call / after_tool_call into Codex"
}

install_claude() {
  heading "Installing Claude Code adapter"
  local target="$INSTALL_DIR/adapters/claude-code"
  rm -rf "$target"
  mkdir -p "$target"
  if ! provide_file "sift_core.py" "$target/sift_core.py"; then
    err "failed to install sift_core.py for Claude Code — check $LOG"
    return 1
  fi
  if ! provide_file "adapters/claude-code/adapter.py" "$target/adapter.py"; then
    err "failed to install Claude Code adapter.py — check $LOG"
    return 1
  fi
  log "Claude Code adapter files installed at $target — wire adapter.pre_tool_use / post_tool_use into Claude Code"
}

# ── terminal logo ─────────────────────────────────────────────────

print_logo() {
  echo ''
  echo '⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⡀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀'
  echo '⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣼⣿⣿⣷⣄⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀'
  echo '⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣿⣿⣿⣿⣿⣷⣄⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀'
  echo '⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣿⣿⣿⣿⣿⣿⣿⣷⣄⠀⠀⠀⠀⠀⠀⠀⠀'
  echo '⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⣀⣤⣤⣤⣤⣤⣤⣤⣤⣤⣤⡤⠀⠀⠀⣀⣠⣤⣤⣤⣤⣤⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣷⣄⠀⠀⠀'
  echo '⠀⠀⠀⠀⠀⠀⠀⠀⢠⣾⣿⣿⣿⣿⣿⣿⣿⣿⣿⠟⠁⢀⣴⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣷⣄⠀⠀'
  echo '⠀⠀⠀⠀⠀⠀⠀⣰⡿⠿⠿⠿⠿⠿⠿⠿⠿⠛⠛⠁⠀⢀⣾⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣷⠄'
  echo '⠀⠀⠀⠀⠀⠀⠀⠁⠀⣀⣀⣀⣀⣀⣀⣀⣀⣀⠀⠀⠀⢀⣾⣿⣿⣿⠋⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣀⣀⣀⣀⣀⣀⣀⠀'
  echo '⠀⠀⠀⠀⠀⠀⠀⣴⣿⣿⣿⣿⣿⣿⣿⣿⣿⠏⠀⠀⢀⣾⣿⣿⣿⠇⠀⣴⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⡟⠀⢀⣾⣿⣿⣿⣿⣿⣿⠏⠀'
  echo '⠀⠀⠀⠀⠀⠀⠼⠿⠿⠿⠿⠿⠿⠿⠿⠛⠁⠀⠀⢀⣾⣿⣿⣿⠏⠀⣰⣿⣿⣿⣿⣿⣿⣿⣿⣿⠟⠀⢀⣾⣿⣿⣿⣿⣿⡿⠏⠀⠀'
  echo '⠀⠀⠀⠀⠀⢀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣠⣴⠃⠀⣾⣿⣿⣿⠏⠀⣰⣿⣿⣿⡟⠉⠀⠀⠀⠀⠀⢀⣾⣿⣿⣿⠏⠀⠀⠀⠀⠀⠀⠀'
  echo '⠀⠀⢀⣴⣾⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⡿⠁⠀⣼⣿⣿⣿⠏⠀⣰⣿⣿⣿⡟⠀⢠⣶⣶⣶⣶⠀⠀⣾⣿⣿⣿⠏⠀⠀⠀⠀⠀⠀⠀'
  echo '⠀⠠⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠟⠋⠀⠠⠾⠿⠿⠿⠋⠀⣰⣿⣿⣿⡿⠀⢠⣿⣿⣿⣿⠃⠀⣼⣿⣿⣿⡟⠀⠀⠀⠀⠀⠀⠀⠀'
  echo '⠀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣴⣿⣿⣿⡿⠁⢀⣾⣿⣿⣿⠃⠀⣼⣿⣿⣿⡟⠀⠀⠀⠀⠀⠀⠀⠀'
  echo '⠈⠻⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⡿⠁⢀⣾⣿⣿⣿⠃⠀⣸⣿⣿⣿⡟⠀⠀⠀⠀⠀⠀⠀⠀⠀'
  echo '⠀⠀⠙⢿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⠿⠋⠀⢠⣾⣿⣿⡿⠃⠀⠀⣰⣿⣿⣿⠟⠀⠀⠀⠀⠀⠀⠀⠀⠀'
  echo '⠀⠀⠀⠀⠙⢿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀'
  echo '⠀⠀⠀⠀⠀⠀⠙⢿⣿⣿⣿⣿⣿⣿⣿⣿⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀'
  echo '⠀⠀⠀⠀⠀⠀⠀⠀⠙⢿⣿⣿⣿⣿⣿⣿⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀'
  echo '⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠹⣿⣿⣿⣿⣿⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀'
  echo '⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⠻⣿⣿⡿⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀'
  echo '⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⠙⠉⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀'
  echo ''
  echo "SIFT $VERSION"
  echo ''
}

# ── interactive arrow-key menu ────────────────────────────────────

show_menu() {
  # Build menu from detected hosts only (plus ALL and QUIT)
  local items=("ALL")
  for h in "${DETECTED[@]}"; do
    items+=("$(host_label "$h")")
  done
  items+=("QUIT")

  local total=${#items[@]}
  local selected=0

  # Hide cursor
  echo -ne "\033[?25l"

  draw() {
    clear
    print_logo
    echo ""
    echo "   Where do you want to install?"
    echo ""
    local i=0
    for item in "${items[@]}"; do
      if [[ $i -eq $selected ]]; then
        echo "   ▶ $item"
      else
        echo "     $item"
      fi
      i=$((i+1))
    done
    echo ""
    echo "   ↑↓ to move, Enter to select"
  }

  draw

  # Non-interactive mode: default to ALL (no TTY)
  if [[ ! -t 0 ]]; then
    echo -ne "\033[?25h"
    MENU_CHOICE="ALL"
    log "non-interactive — defaulting to ALL"
    return
  fi

  local idle=0
  while true; do
    # Read first byte (wait up to 30s)
    IFS= read -rsn1 -t 30 key || {
      idle=$((idle + 1))
      if [[ $idle -ge 3 ]]; then
        echo -ne "\\033[?25h"
        err "no input for 90 seconds — defaulting to ALL"
        MENU_CHOICE="ALL"
        return
      fi
      continue
    }
    idle=0

    if [[ "$key" == $'\x1b' ]]; then
      IFS= read -rsn1 -t 1 key2 || key2=""
      IFS= read -rsn1 -t 1 key3 || key3=""
      case "${key2}${key3}" in
        '[A') selected=$(( (selected - 1 + total) % total )) ; draw ;;
        '[B') selected=$(( (selected + 1) % total )) ; draw ;;
      esac
    elif [[ "$key" == '' || "$key" == $'\r' || "$key" == $'\n' ]]; then
      break
    fi
  done

  # Show cursor
  echo -ne "\033[?25h"
  MENU_CHOICE="${items[$selected]}"
}

run_choice() {
  local choice="$MENU_CHOICE"
  local failed=0

  case "$choice" in
    QUIT)
      log "aborted."
      exit 0
      ;;

    ALL)
      for h in "${DETECTED[@]}"; do
        case "$h" in
          hermes)   install_hermes || failed=1 ;;
          vscode)   install_vscode || failed=1 ;;
          openclaw) install_openclaw || failed=1 ;;
          codex)    install_codex || failed=1 ;;
          claude)   install_claude || failed=1 ;;
        esac
      done
      ;;

    *)
      local hk
      hk="$(host_key_for_label "$choice")"
      case "$hk" in
        hermes)   install_hermes || failed=1 ;;
        vscode)   install_vscode || failed=1 ;;
        openclaw) install_openclaw || failed=1 ;;
        codex)    install_codex || failed=1 ;;
        claude)   install_claude || failed=1 ;;
        "")       log "unknown choice: $choice" ;;
      esac
      ;;
  esac

  return $failed
}

show_summary() {
  local had_failures="$1"

  echo ""
  if [[ "$had_failures" -eq 1 ]]; then
    echo "══════════════════════════════════════════════════════════════════════════════"
    echo "  sift $VERSION install — SOME STEPS FAILED"
    echo "══════════════════════════════════════════════════════════════════════════════"
    echo ""
    echo "Some installations did not complete successfully."
    echo "Log file: $LOG"
    echo ""
    echo "To retry:"
    echo "  curl -fsSL $REPO_RAW/install.sh | bash"
    echo ""
    echo "Or skip hosts you don't need:"
    echo "  SIFT_SKIP_HOSTS=\"openclaw,codex\" ./install.sh"
    echo ""
  else
    echo "=========================================="
    echo "  sift $VERSION install complete"
    echo "=========================================="
    echo ""
    echo "Installed at:"
    echo "  Core:         $INSTALL_DIR/sift_core.py"
    echo "  Adapters:     $INSTALL_DIR/adapters/"
    echo "  Hermes plugin: $HOME/.hermes/plugins/sift/  (if Hermes was selected)"
    echo ""
    echo "To re-run the installer later:"
    echo "  curl -fsSL $REPO_RAW/install.sh | bash"
    echo ""
  fi
}

main() {
  OS="$(os_detect)"
  log "OS: $OS"
  mkdir -p "$INSTALL_DIR"

  # Show what was detected (and why skipped)
  if [[ ${#SKIP_ARRAY[@]:-0} -gt 0 ]]; then
    log "Skipping hosts: ${SKIP_ARRAY[*]:-}"
  fi
  if [[ ${#INCLUDE_ARRAY[@]:-0} -gt 0 ]]; then
    log "Including hosts: ${INCLUDE_ARRAY[*]:-}"
  fi

  if ! ensure_tools; then
    err "Required tools missing — aborting."
    show_summary 1
    exit 1
  fi

  if ! ensure_python_deps; then
    err "python3 dependency check failed — aborting."
    show_summary 1
    exit 1
  fi

  detect_hosts

  if [[ ${#DETECTED[@]} -eq 0 ]]; then
    log "No supported hosts detected. Installing core only."
    if ! provide_file "sift_core.py" "$INSTALL_DIR/sift_core.py"; then
      err "core file not available locally or on GitHub — check $LOG"
      show_summary 1
      exit 1
    fi
    show_summary 0
    exit 0
  fi

  log "Detected hosts: $(printf '%s ' "${DETECTED[@]}")"

  show_menu
  run_choice
  local install_result=$?

  show_summary "$install_result"

  if [[ "$install_result" -ne 0 ]]; then
    exit 1
  fi
}

main "$@"
