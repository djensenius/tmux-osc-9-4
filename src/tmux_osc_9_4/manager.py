from __future__ import annotations

from tmux_osc_9_4.osc94 import BEL, Osc94Command, make_command
from tmux_osc_9_4.reconcile import PaneProgressState, prune_missing_panes, visible_command_for_client
from tmux_osc_9_4.state_store import ClientRenderState, StateStore
from tmux_osc_9_4.tmux_runtime import TmuxClient, TmuxRuntime


class Osc94Manager:
    def __init__(self, runtime: TmuxRuntime, store: StateStore) -> None:
        self.runtime = runtime
        self.store = store

    def record_command(self, pane_id: str, command: Osc94Command) -> None:
        with self.store.lock():
            generation = self.store.next_generation(pane_id)
            pane_state = PaneProgressState(
                pane_id=pane_id,
                command=command if command.active else None,
                generation=generation,
            )
            self.store.save_pane_state(pane_state)
            self._sync_locked()

    def sync(self) -> None:
        with self.store.lock():
            self._sync_locked()

    def _sync_locked(self) -> None:
        panes = set(self.runtime.list_pane_ids())
        pane_states = prune_missing_panes(self.store.load_pane_states(), panes)
        self.store.replace_pane_states(pane_states)

        clients = self.runtime.list_clients()
        self.store.prune_missing_clients({client.client_tty for client in clients})
        pane_states = self.store.load_pane_states()

        for client in clients:
            self._reconcile_client(client, pane_states)

    def _reconcile_client(self, client: TmuxClient, pane_states: dict[str, PaneProgressState]) -> None:
        desired = visible_command_for_client(client.visible_pane_id, pane_states)
        existing = self.store.load_client_state(client.client_tty)
        desired_state_code = None if desired is None else desired.state_code
        desired_progress = None if desired is None else desired.progress

        if (
            existing is not None
            and existing.visible_pane_id == client.visible_pane_id
            and existing.state_code == desired_state_code
            and existing.progress == desired_progress
        ):
            return

        emitted = make_command(0, 0, BEL) if desired is None else desired
        payload = emitted.raw or emitted.encode()
        wrote = self.runtime.write_to_client_tty(client.client_tty, payload)
        if not wrote:
            self.store.remove_client_state(client.client_tty)
            return
        self.store.save_client_state(
            ClientRenderState(
                client_tty=client.client_tty,
                visible_pane_id=client.visible_pane_id,
                state_code=desired_state_code,
                progress=desired_progress,
            )
        )
