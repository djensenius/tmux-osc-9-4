#!/usr/bin/env bash
set -euo pipefail

PLUGIN_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

tmux_get_option() {
    local option_name="$1"
    local default_value="${2:-}"
    local value

    value="$(tmux show-option -gqv "$option_name" || true)"
    if [[ -z "$value" ]]; then
        printf '%s\n' "$default_value"
    else
        printf '%s\n' "$value"
    fi
}

osc94_enabled() {
    [[ "$(tmux_get_option '@osc94_enabled' 'on')" == "on" ]]
}

osc94_state_dir() {
    tmux_get_option "@osc94_state_dir" "${XDG_STATE_HOME:-$HOME/.local/state}/tmux-osc-9-4"
}

osc94_python_bin() {
    tmux_get_option "@osc94_python_bin" "python3"
}

