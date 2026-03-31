#!/usr/bin/env bash
set -euo pipefail

CURRENT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$CURRENT_DIR/common.sh"

if ! osc94_enabled; then
    exit 0
fi

while IFS= read -r pane_id; do
    [[ -z "$pane_id" ]] && continue
    command="$(printf "%q observe --pane-id %q" "$PLUGIN_DIR/scripts/run-plugin.sh" "$pane_id")"
    tmux pipe-pane -o -t "$pane_id" "$command"
done < <(tmux list-panes -a -F '#{pane_id}')

