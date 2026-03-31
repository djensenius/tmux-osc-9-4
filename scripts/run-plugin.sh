#!/usr/bin/env bash
set -euo pipefail

CURRENT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$CURRENT_DIR/common.sh"

if ! osc94_enabled; then
    exit 0
fi

PYTHON_BIN="$(osc94_python_bin)"
STATE_DIR="$(osc94_state_dir)"
mkdir -p "$STATE_DIR"

PYTHONPATH="$PLUGIN_DIR/src" exec "$PYTHON_BIN" "$PLUGIN_DIR/scripts/plugin.py" --state-dir "$STATE_DIR" "$@"

