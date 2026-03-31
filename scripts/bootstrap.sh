#!/usr/bin/env bash
set -euo pipefail

CURRENT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEFAULT_STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/tmux-osc-9-4"

tmux set-option -gq "@osc94_enabled" "on"
tmux set-option -gq "@osc94_state_dir" "$DEFAULT_STATE_DIR"
tmux set-option -gq "@osc94_debug" "off"
tmux set-option -gq "@osc94_restore_hidden_on_refocus" "on"
tmux set-option -gq "@osc94_python_bin" "python3"

mkdir -p "$DEFAULT_STATE_DIR"

HOOK_COMMAND="$CURRENT_DIR/scripts/sync.sh"

tmux set-hook -g after-new-window "run-shell '$HOOK_COMMAND'"
tmux set-hook -g after-select-pane "run-shell '$HOOK_COMMAND'"
tmux set-hook -g after-select-window "run-shell '$HOOK_COMMAND'"
tmux set-hook -g after-split-window "run-shell '$HOOK_COMMAND'"
tmux set-hook -g after-kill-pane "run-shell '$HOOK_COMMAND'"
tmux set-hook -g client-attached "run-shell '$HOOK_COMMAND'"
tmux set-hook -g client-detached "run-shell '$HOOK_COMMAND'"
tmux set-hook -g client-session-changed "run-shell '$HOOK_COMMAND'"
tmux set-hook -g session-window-changed "run-shell '$HOOK_COMMAND'"

"$HOOK_COMMAND"
