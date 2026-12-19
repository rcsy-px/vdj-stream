#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
case "${1:-}" in
  ""|--no-chromium|--with-chromium) ;;
  *) echo "Usage: ./START.command [--no-chromium | --with-chromium]" >&2; exit 1 ;;
esac
if [ -f data/macos-update-active.json ] || [ -f data/macos-update-pending.json ]; then
  for candidate in .venv/bin/python tools/python/*/bin/python3.12; do
    if [ -x "$candidate" ]; then exec "$candidate" scripts/macos/runtime.py start; fi
  done
  echo "Update recovery needs the managed Python. Keep the .cache/app-update-* backup and report this error."
  exit 1
fi
if [ -x .venv/bin/python ] && .venv/bin/python scripts/macos/runtime.py status >/dev/null 2>&1; then
  if [ -n "${1:-}" ]; then
    echo "Stop Companion before changing setup options." >&2
    exit 1
  fi
  exec .venv/bin/python scripts/macos/runtime.py start
fi
if ! bash scripts/macos/setup.sh "$@"; then
  echo "Setup failed. See data/logs/setup-*.log and docs/MACOS.md."
  if [ -t 0 ]; then read -r -p "Press Return to close. " _; fi
  exit 1
fi
exec .venv/bin/python scripts/macos/runtime.py start
