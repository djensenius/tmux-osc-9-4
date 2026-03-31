from __future__ import annotations

import json
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import fcntl

from tmux_osc_9_4.osc94 import BEL, Osc94Command, make_command
from tmux_osc_9_4.reconcile import PaneProgressState


def _safe_name(value: str) -> str:
    return value.replace("/", "_").replace(":", "_")


@dataclass(frozen=True)
class ClientRenderState:
    client_tty: str
    visible_pane_id: str | None
    state_code: int | None
    progress: int | None


class StateStore:
    def __init__(self, state_dir: Path) -> None:
        self.state_dir = state_dir
        self.panes_dir = self.state_dir / "panes"
        self.clients_dir = self.state_dir / "clients"
        self.lock_path = self.state_dir / "state.lock"
        self.panes_dir.mkdir(parents=True, exist_ok=True)
        self.clients_dir.mkdir(parents=True, exist_ok=True)
        self.lock_path.touch(exist_ok=True)

    @contextmanager
    def lock(self):
        with self.lock_path.open("r+", encoding="utf-8") as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)

    def next_generation(self, pane_id: str) -> int:
        existing = self.load_pane_states().get(pane_id)
        return 1 if existing is None else existing.generation + 1

    def load_pane_states(self) -> dict[str, PaneProgressState]:
        pane_states: dict[str, PaneProgressState] = {}
        for path in self.panes_dir.glob("*.json"):
            data = json.loads(path.read_text(encoding="utf-8"))
            command = None
            state_code = data.get("state_code")
            progress = data.get("progress")
            if state_code is not None and progress is not None:
                command = make_command(state_code, progress, BEL)
            pane_states[data["pane_id"]] = PaneProgressState(
                pane_id=data["pane_id"],
                command=command,
                generation=int(data.get("generation", 0)),
            )
        return pane_states

    def save_pane_state(self, pane_state: PaneProgressState) -> None:
        path = self.panes_dir / f"{_safe_name(pane_state.pane_id)}.json"
        payload = {
            "pane_id": pane_state.pane_id,
            "generation": pane_state.generation,
            "state_code": None if pane_state.command is None else pane_state.command.state_code,
            "progress": None if pane_state.command is None else pane_state.command.progress,
        }
        path.write_text(json.dumps(payload, sort_keys=True), encoding="utf-8")

    def replace_pane_states(self, pane_states: dict[str, PaneProgressState]) -> None:
        self.prune_missing_panes(set(pane_states))

    def prune_missing_panes(self, existing_pane_ids: set[str]) -> None:
        for path in self.panes_dir.glob("*.json"):
            data = json.loads(path.read_text(encoding="utf-8"))
            if data["pane_id"] not in existing_pane_ids:
                path.unlink(missing_ok=True)

    def load_client_state(self, client_tty: str) -> ClientRenderState | None:
        path = self.clients_dir / f"{_safe_name(client_tty)}.json"
        if not path.exists():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        return ClientRenderState(
            client_tty=data["client_tty"],
            visible_pane_id=data.get("visible_pane_id"),
            state_code=data.get("state_code"),
            progress=data.get("progress"),
        )

    def save_client_state(self, client_state: ClientRenderState) -> None:
        path = self.clients_dir / f"{_safe_name(client_state.client_tty)}.json"
        payload = {
            "client_tty": client_state.client_tty,
            "visible_pane_id": client_state.visible_pane_id,
            "state_code": client_state.state_code,
            "progress": client_state.progress,
        }
        path.write_text(json.dumps(payload, sort_keys=True), encoding="utf-8")

    def prune_missing_clients(self, existing_client_ttys: set[str]) -> None:
        for path in self.clients_dir.glob("*.json"):
            data = json.loads(path.read_text(encoding="utf-8"))
            if data["client_tty"] not in existing_client_ttys:
                path.unlink(missing_ok=True)

    def remove_client_state(self, client_tty: str) -> None:
        path = self.clients_dir / f"{_safe_name(client_tty)}.json"
        path.unlink(missing_ok=True)
