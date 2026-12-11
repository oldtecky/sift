#!/usr/bin/env bash
# sift installer — one-command cross-host setup for Old Technologies
# curl -fsSL https://raw.githubusercontent.com/oldtechnologies/sift/master/install.sh | bash
set -uo pipefail

REPO_RAW="https://raw.githubusercontent.com/oldtechnologies/sift/master"
INSTALL_DIR="$HOME/.sift"
LOG="$INSTALL_DIR/install.log"
VERSION="0.0.1"

os_detect() {
  case "$(uname -s)" in
    Darwin*) echo "macos" ;;
    Linux*)  echo "linux" ;;
    CYGWIN*|MINGW*|MSYS*) echo "windows" ;;
    *) echo "unknown" ;;
  esac
}

have_cmd() { command -v "$1" >/dev/null 2>&1; }

log() { echo "[sift] $*"; }

need_python() {
  if ! have_cmd python3; then
    log "python3 is required but not installed."
    case "$OS" in
      macos) echo "Install: brew install python" ;;
      linux) echo "Install: sudo apt install python3 python3-pip" ;;
      windows) echo "Install from https://python.org or use winget/choco" ;;
    esac
    return 1
  fi
  if ! python3 -c "import httpx" 2>/dev/null; then
    log "installing httpx dependency…"
    if have_cmd pip3; then pip3 install --quiet httpx 2>>"$LOG" || python3 -m pip install --quiet httpx 2>>"$LOG" || true; fi
  fi
  return 0
}

download_file() {
  local remote="$1" local_dest="$2"
  mkdir -p "$(dirname "$local_dest")"
  if have_cmd curl; then
    curl -fsSL "$REPO_RAW/$remote" -o "$local_dest" 2>>"$LOG" || return 1
  elif have_cmd wget; then
    wget -q "$REPO_RAW/$remote" -O "$local_dest" 2>>"$LOG" || return 1
  else
    log "neither curl nor wget available"; return 1
  fi
}

# ── host detection ──────────────────────────────────────────────
DETECTED=()

detect_hosts() {
  DETECTED=()
  if have_cmd hermes || [[ -f "$HOME/.hermes/config.yaml" ]]; then
    DETECTED+=("hermes")
  fi
  if have_cmd code || have_cmd cursor || have_cmd antigravity || [[ -d "$HOME/.antigravity-ide" ]]; then
    DETECTED+=("vscode")
  fi
  if have_cmd openclaw || [[ -d "$HOME/.openclaw" ]]; then
    DETECTED+=("openclaw")
  fi
  if have_cmd codex || [[ -d "$HOME/.codex" ]]; then
    DETECTED+=("codex")
  fi
  if have_cmd claude || have_cmd claude-code; then
    DETECTED+=("claude")
  fi
}

host_label() {
  case "$1" in
    hermes)   echo "Hermes Agent" ;;
    vscode)   echo "VSCode / VSCode Forks (Antigravity, Cursor, etc.)" ;;
    openclaw) echo "OpenClaw" ;;
    codex)    echo "Codex CLI" ;;
    claude)   echo "Claude Code" ;;
    *)        echo "$1" ;;
  esac
}

# ── per-host installers ─────────────────────────────────────────
install_hermes() {
  log "installing Hermes plugin…"
  local target="$HOME/.hermes/plugins/sift"
  rm -rf "$target"
  mkdir -p "$target"
  download_file "adapters/hermes/__init__.py" "$target/__init__.py" || cp "$INSTALL_DIR/adapters/hermes/__init__.py" "$target/__init__.py"
  download_file "adapters/hermes/plugin.yaml" "$target/plugin.yaml" || cp "$INSTALL_DIR/adapters/hermes/plugin.yaml" "$target/plugin.yaml"
  download_file "sift_core.py" "$target/sift_core.py" || cp "$INSTALL_DIR/sift_core.py" "$target/sift_core.py"
  if have_cmd hermes; then
    hermes plugins disable sift 2>/dev/null || true
    hermes plugins enable sift || log "enable failed — run: hermes plugins enable sift"
  fi
  log "Hermes plugin installed at $target"
}

install_vscode() {
  log "installing VSCode extension adapter…"
  local target="$INSTALL_DIR/adapters/vscode"
  mkdir -p "$target"
  download_file "adapters/vscode/extension.ts" "$target/extension.ts" || cp "$INSTALL_DIR/adapters/vscode/extension.ts" "$target/extension.ts"
  log "adapter at $target/extension.ts — package with vsce and install in your VSCode fork"
}

install_openclaw() {
  log "installing OpenClaw adapter…"
  local target="$INSTALL_DIR/adapters/openclaw"
  mkdir -p "$target"
  download_file "sift_core.py" "$target/sift_core.py" || cp "$INSTALL_DIR/sift_core.py" "$target/sift_core.py"
  download_file "adapters/openclaw/adapter.py" "$target/adapter.py" || cp "$INSTALL_DIR/adapters/openclaw/adapter.py" "$target/adapter.py"
  log "done — wire adapter.on_tool_start / on_tool_result into OpenClaw hooks"
}

install_codex() {
  log "installing Codex adapter…"
  local target="$INSTALL_DIR/adapters/codex"
  mkdir -p "$target"
  download_file "sift_core.py" "$target/sift_core.py" || cp "$INSTALL_DIR/sift_core.py" "$target/sift_core.py"
  download_file "adapters/codex/adapter.py" "$target/adapter.py" || cp "$INSTALL_DIR/adapters/codex/adapter.py" "$target/adapter.py"
  log "done — wire adapter.before_tool_call / after_tool_call into Codex"
}

install_claude() {
  log "installing Claude Code adapter…"
  local target="$INSTALL_DIR/adapters/claude-code"
  mkdir -p "$target"
  download_file "sift_core.py" "$target/sift_core.py" || cp "$INSTALL_DIR/sift_core.py" "$target/sift_core.py"
  download_file "adapters/claude-code/adapter.py" "$target/adapter.py" || cp "$INSTALL_DIR/adapters/claude-code/adapter.py" "$target/adapter.py"
  log "done — wire adapter.pre_tool_use / post_tool_use into Claude Code"
}

# ── API key ─────────────────────────────────────────────────────
setup_api_key() {
  echo ""
  echo "=========================================="
  echo "  sift needs OPENROUTER_API_KEY"
  echo "=========================================="
  echo "Get one free at: https://openrouter.ai/keys"
  echo ""

  if [[ -n "${OPENROUTER_API_KEY:-}" ]]; then
    log "OPENROUTER_API_KEY already set in environment — skipping."
    return 0
  fi

  read -r -p "Paste your OpenRouter API key (or press Enter to skip): " key < /dev/tty
  if [[ -n "$key" ]]; then
    echo "export OPENROUTER_API_KEY='$key'" >> "$HOME/.bashrc"
    echo "export OPENROUTER_API_KEY='$key'" >> "$HOME/.zshrc" 2>/dev/null || true
    export OPENROUTER_API_KEY="$key"
    log "saved to ~/.bashrc / ~/.zshrc"
  else
    log "skipped — set OPENROUTER_API_KEY manually before using sift"
  fi
}

# ── menu state (global) ─────────────────────────────────────────
declare -g MENU_OPTS=()
declare -g ALL_IDX=""

show_menu() {
  echo ""
  echo "╔════════════════════════════════════════╗"
  echo "║   sift $VERSION — Old Technologies      ║"
  echo "╠════════════════════════════════════════╣"
  echo "║  Detected on this system:               ║"
  local i=1
  MENU_OPTS=()
  for h in "${DETECTED[@]}"; do
    echo "║   $i) $(host_label "$h")"
    MENU_OPTS+=("$h")
    i=$((i+1))
  done
  echo "║   $i) ALL (install all detected)   ← Enter default"
  ALL_IDX="$i"
  i=$((i+1))
  echo "║   $i) Quit (q)"
  echo "╚════════════════════════════════════════╝"
  echo ""
  read -r -p "Choice [Enter=ALL, q=Quit]: " choice < /dev/tty
  choice="$(echo "$choice" | tr '[:upper:]' '[:lower:]')"
  choice="${choice:-$ALL_IDX}"
  MENU_CHOICE="$choice"
}

run_choice() {
  local choice="$MENU_CHOICE"

  # Quit
  if [[ "$choice" == "q" ]]; then
    log "aborted."
    exit 0
  fi

  # ALL
  if [[ "$choice" == "$ALL_IDX" ]] || [[ "$choice" == "all" ]] || [[ "$choice" == "a" ]]; then
    for h in "${DETECTED[@]}"; do
      case "$h" in
        hermes) install_hermes ;;
        vscode) install_vscode ;;
        openclaw) install_openclaw ;;
        codex) install_codex ;;
        claude) install_claude ;;
      esac
    done
    return
  fi

  # Individual selections (comma-separated allowed)
  IFS=',' read -ra parts <<< "$choice"
  for p in "${parts[@]}"; do
    p="$(echo "$p" | tr -d '[:space:]')"
    if [[ -z "$p" ]]; then continue; fi
    if [[ "$p" =~ ^[0-9]+$ ]]; then
      local idx=$((p-1))
      if [[ $idx -ge 0 && $idx -lt ${#DETECTED[@]} ]]; then
        local h="${DETECTED[$idx]}"
        case "$h" in
          hermes) install_hermes ;;
          vscode) install_vscode ;;
          openclaw) install_openclaw ;;
          codex) install_codex ;;
          claude) install_claude ;;
        esac
      else
        log "skipping invalid choice: $p"
      fi
    else
      log "skipping invalid choice: $p"
    fi
  done
}

show_summary() {
  echo ""
  echo "=========================================="
  echo "  sift $VERSION install complete"
  echo "=========================================="
  echo "Core:   $INSTALL_DIR/sift_core.py"
  echo "Adapters: $INSTALL_DIR/adapters/"
  echo ""
  echo "Re-run to update:"
  echo "  curl -fsSL $REPO_RAW/install.sh | bash"
  echo ""
}

main() {
  OS="$(os_detect)"
  log "OS: $OS"
  mkdir -p "$INSTALL_DIR"
  exec > >(tee -a "$LOG") 2>&1

  download_file "sift_core.py" "$INSTALL_DIR/sift_core.py"
  download_file "adapters/hermes/__init__.py" "$INSTALL_DIR/adapters/hermes/__init__.py"
  download_file "adapters/hermes/plugin.yaml" "$INSTALL_DIR/adapters/hermes/plugin.yaml"
  download_file "adapters/vscode/extension.ts" "$INSTALL_DIR/adapters/vscode/extension.ts"
  download_file "adapters/openclaw/adapter.py" "$INSTALL_DIR/adapters/openclaw/adapter.py"
  download_file "adapters/codex/adapter.py" "$INSTALL_DIR/adapters/codex/adapter.py"
  download_file "adapters/claude-code/adapter.py" "$INSTALL_DIR/adapters/claude-code/adapter.py"

  detect_hosts

  if [[ ${#DETECTED[@]} -eq 0 ]]; then
    log "No supported hosts detected. Installing core only."
    setup_api_key
    show_summary
    exit 0
  fi

  show_menu
  run_choice

  setup_api_key
  show_summary
}

main "$@"
