from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tmux_osc_9_4.manager import Osc94Manager
from tmux_osc_9_4.osc94 import BEL, make_command
from tmux_osc_9_4.state_store import StateStore
from tmux_osc_9_4.tmux_runtime import TmuxClient


class FakeRuntime:
    def __init__(self) -> None:
        self.clients: list[TmuxClient] = []
        self.pane_ids: list[str] = []
        self.writes: list[tuple[str, bytes]] = []

    def list_clients(self) -> list[TmuxClient]:
        return list(self.clients)

    def list_pane_ids(self) -> list[str]:
        return list(self.pane_ids)

    def write_to_client_tty(self, client_tty: str, payload: bytes) -> bool:
        self.writes.append((client_tty, payload))
        return True


class ManagerTests(unittest.TestCase):
    def make_manager(self) -> tuple[Osc94Manager, FakeRuntime]:
        runtime = FakeRuntime()
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        store = StateStore(Path(temp_dir.name))
        return Osc94Manager(runtime=runtime, store=store), runtime

    def test_sync_emits_visible_pane_progress(self) -> None:
        manager, runtime = self.make_manager()
        runtime.pane_ids = ["%1"]
        runtime.clients = [TmuxClient(client_tty="/tmp/client", visible_pane_id="%1")]

        manager.record_command("%1", make_command(3, 0))

        self.assertEqual(runtime.writes, [("/tmp/client", b"\x1b]9;4;3;0\x07")])

    def test_sync_clears_when_switching_to_pane_without_progress(self) -> None:
        manager, runtime = self.make_manager()
        runtime.pane_ids = ["%1", "%2"]
        runtime.clients = [TmuxClient(client_tty="/tmp/client", visible_pane_id="%1")]

        manager.record_command("%1", make_command(1, 25))
        runtime.writes.clear()

        runtime.clients = [TmuxClient(client_tty="/tmp/client", visible_pane_id="%2")]
        manager.sync()

        self.assertEqual(runtime.writes, [("/tmp/client", b"\x1b]9;4;0;0\x07")])

    def test_hidden_pane_clear_does_not_clear_visible_active_pane(self) -> None:
        manager, runtime = self.make_manager()
        runtime.pane_ids = ["%1", "%2"]
        runtime.clients = [TmuxClient(client_tty="/tmp/client", visible_pane_id="%1")]

        manager.record_command("%1", make_command(3, 0))
        manager.record_command("%2", make_command(3, 0))
        runtime.writes.clear()

        manager.record_command("%2", make_command(0, 0))

        self.assertEqual(runtime.writes, [])

    def test_sync_prunes_stale_panes(self) -> None:
        manager, runtime = self.make_manager()
        runtime.pane_ids = ["%1"]
        runtime.clients = [TmuxClient(client_tty="/tmp/client", visible_pane_id="%1")]

        manager.record_command("%1", make_command(1, 10))
        runtime.pane_ids = []
        runtime.clients = []
        manager.sync()

        self.assertEqual(manager.store.load_pane_states(), {})

    def test_sync_preserves_original_terminator_when_available(self) -> None:
        manager, runtime = self.make_manager()
        runtime.pane_ids = ["%1"]
        runtime.clients = [TmuxClient(client_tty="/tmp/client", visible_pane_id="%1")]

        manager.record_command("%1", make_command(1, 10))
        runtime.writes.clear()
        command = make_command(1, 42, b"\x1b\\")
        command = command.__class__(state_code=1, progress=42, raw=b"\x1b]9;4;1;42\x1b\\", terminator=b"\x1b\\")
        manager.record_command("%1", command)

        self.assertEqual(runtime.writes, [("/tmp/client", b"\x1b]9;4;1;42\x1b\\")])


if __name__ == "__main__":
    unittest.main()
