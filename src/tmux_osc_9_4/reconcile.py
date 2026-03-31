from __future__ import annotations

from dataclasses import dataclass

from tmux_osc_9_4.osc94 import Osc94Command


@dataclass(frozen=True)
class PaneProgressState:
    pane_id: str
    command: Osc94Command | None
    generation: int = 0

    @property
    def active(self) -> bool:
        return self.command is not None and self.command.active


def visible_command_for_client(visible_pane_id: str | None, pane_states: dict[str, PaneProgressState]) -> Osc94Command | None:
    if visible_pane_id is None:
        return None

    pane_state = pane_states.get(visible_pane_id)
    if pane_state is None or not pane_state.active:
        return None

    return pane_state.command


def prune_missing_panes(
    pane_states: dict[str, PaneProgressState], existing_pane_ids: set[str]
) -> dict[str, PaneProgressState]:
    return {pane_id: state for pane_id, state in pane_states.items() if pane_id in existing_pane_ids}

