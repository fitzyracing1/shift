#!/data/data/com.termux/files/usr/bin/sh
# Shift installer for Termux.
#
# Usage:
#   sh install.sh                 # show the four options
#   sh install.sh mcp             # install shift-mcp
#   sh install.sh connect         # install shift-mcp + shift-connect
#   sh install.sh live            # install shift-mcp + shift-live
#   sh install.sh bridge          # install shift-bridge
#   sh install.sh check           # check prerequisites only
#
# Until the packages are on PyPI they are installed from GitHub.
set -eu

BASE="git+https://github.com/fitzyracing1"
CHOICE="${1:-list}"

check() {
  echo "Termux: $(printf '%s' "${PREFIX:-}" | grep -q com.termux && echo yes || echo no)"
  for t in python git cloudflared termux-battery-status; do
    if command -v "$t" >/dev/null 2>&1; then echo "  [x] $t"; else echo "  [ ] $t"; fi
  done
}

ensure_base() {
  if command -v pkg >/dev/null 2>&1; then
    pkg install -y python git || true
  fi
  command -v python >/dev/null 2>&1 || { echo "python is required (pkg install python)" >&2; exit 1; }
}

case "$CHOICE" in
  list|-h|--help)
    cat <<'TXT'
Shift: four ways to use your Termux phone through MCP
  mcp      Option 1: standalone Termux MCP server            (shift-mcp)
  connect  Option 2: connect your phone as a remote MCP now  (shift-connect)
  live     Option 3: always-on live MCP on your phone        (shift-live)
  bridge   Option 4: expose the existing Super phone bridge  (shift-bridge)
  check    check prerequisites
Run: sh install.sh <mcp|connect|live|bridge>
TXT
    ;;
  check) check ;;
  mcp|1)
    ensure_base
    pkg install -y termux-api 2>/dev/null || true
    python -m pip install "$BASE/shift-mcp"
    echo "Next: shift-mcp doctor" ;;
  connect|2)
    ensure_base
    pkg install -y cloudflared 2>/dev/null || true
    python -m pip install "$BASE/shift-mcp" "$BASE/shift-connect"
    echo "Next: shift-mcp serve --http --port 8765   (then, in another session)  shift-connect up --verify" ;;
  live|3)
    ensure_base
    pkg install -y termux-api cloudflared 2>/dev/null || true
    python -m pip install "$BASE/shift-mcp" "$BASE/shift-live"
    echo "Next: shift-live start   (status: shift-live status)" ;;
  bridge|4)
    ensure_base
    python -m pip install "$BASE/shift-bridge"
    echo "Next: shift-bridge status   (needs the Super phone bridge: superuser --http)" ;;
  *) echo "unknown option: $CHOICE" >&2; exit 2 ;;
esac
