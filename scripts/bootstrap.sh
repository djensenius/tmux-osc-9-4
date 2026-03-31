#!/usr/bin/env bash
set -euo pipefail

CURRENT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEFAULT_STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/tmux-osc-9-4"

tmux set-option -gq "@osc94_enabled" "on"
tmux set-option -gq "@osc94_state_dir" "$DEFAULT_STATE_DIR"
tmux set-option -gq "@osc94_debug" "off"
tmux set-option -gq "@osc94_restore_hidden_on_refocus" "on"

mkdir -p "$DEFAULT_STATE_DIR"

tmux display-message "[tmux-osc-9-4] bootstrap complete (core engine only; tmux hooks arrive in the next implementation stage)"

