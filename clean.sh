#!/usr/bin/env bash
# sift clean — remove sift installation artifacts everywhere
# curl -fsSL https://raw.githubusercontent.com/oldtechnologies/sift/master/clean.sh | bash
set -uo pipefail

VERSION="${SIFT_VERSION:-0.0.1}"
INSTALL_DIR="$HOME/.sift"
HERMES_PLUGIN_DIR="$HOME/.hermes/plugins/sift"
LOG="$INSTALL_DIR/install.log"

log() { echo "[sift-clean] $*"; }
err() { echo "[sift-clean] ERROR: $*" >&2; }
warn() { echo "[sift-clean] WARNING: $*" >&2; }
have_cmd() { command -v "$1" >/dev/null 2>&1; }

echo ""
echo "=========================================="
echo "  sift clean — removing all artifacts"
echo "=========================================="

# ── remove Antigravity IDE sift extension ─────────────────────────

antigravity_ext_dir="$HOME/.antigravity-ide/extensions/oldtechnologies.sift-${VERSION}-universal"
if [[ -d "$antigravity_ext_dir" ]]; then
  rm -rf "$antigravity_ext_dir"
  log "removed $antigravity_ext_dir"
else
  log "$antigravity_ext_dir not found — skipping"
fi

# ── remove ~/.sift ──────────────────────────────────────────────

if [[ -d "$INSTALL_DIR" ]]; then
  rm -rf "$INSTALL_DIR"
  log "removed $INSTALL_DIR"
else
  log "$INSTALL_DIR not found — skipping"
fi

# ── remove ~/.hermes/plugins/sift ───────────────────────────────

if [[ -d "$HERMES_PLUGIN_DIR" ]]; then
  rm -rf "$HERMES_PLUGIN_DIR"
  log "removed $HERMES_PLUGIN_DIR"
else
  log "$HERMES_PLUGIN_DIR not found — skipping"
fi

# ── disable sift in Hermes (if enabled) ─────────────────────────

if have_cmd hermes; then
  if hermes plugins list 2>/dev/null | grep -q "sift"; then
    hermes plugins disable sift 2>/dev/null && log "disabled sift plugin in Hermes" || \
      warn "failed to disable sift plugin — run: hermes plugins disable sift"
  else
    log "sift not in Hermes plugin list — skipping disable"
  fi
else
  log "hermes command not found — skipping plugin disable"
fi

# ── remove OPENROUTER_API_KEY from shell configs (old installs) ─

for rc in "$HOME/.bashrc" "$HOME/.zshrc"; do
  if [[ -f "$rc" ]] && grep -q "OPENROUTER_API_KEY" "$rc" 2>/dev/null; then
    # Create backup and remove lines containing OPENROUTER_API_KEY
    cp "$rc" "$rc.bak.$(date +%s)"
    grep -v "OPENROUTER_API_KEY" "$rc" > "$rc.tmp" && mv "$rc.tmp" "$rc"
    log "removed OPENROUTER_API_KEY from $rc (backup saved as $rc.bak.*)"
  fi
done

# ── remove install log if it survived ───────────────────────────

if [[ -f "$LOG" ]]; then
  rm -f "$LOG"
  log "removed install log: $LOG"
fi

echo ""
echo "=========================================="
echo "  sift clean complete"
echo "=========================================="
echo ""
echo "All sift artifacts have been removed."
echo ""
echo "To re-install:"
echo "  curl -fsSL https://raw.githubusercontent.com/oldtechnologies/sift/master/install.sh | bash"
echo ""
