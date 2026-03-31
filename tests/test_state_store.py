from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tmux_osc_9_4.osc94 import make_command
from tmux_osc_9_4.reconcile import PaneProgressState
from tmux_osc_9_4.state_store import ClientRenderState, StateStore


class StateStoreTests(unittest.TestCase):
    def make_store(self) -> StateStore:
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        return StateStore(Path(temp_dir.name))

    def test_malformed_pane_state_is_ignored_and_removed(self) -> None:
        store = self.make_store()
        bad_path = store.panes_dir / "bad.json"
        bad_path.write_text("{not valid", encoding="utf-8")

        pane_states = store.load_pane_states()

        self.assertEqual(pane_states, {})
        self.assertFalse(bad_path.exists())

    def test_replace_pane_states_writes_current_values(self) -> None:
        store = self.make_store()
        pane_state = PaneProgressState(pane_id="%1", command=make_command(1, 50), generation=2)

        store.replace_pane_states({"%1": pane_state})

        loaded = store.load_pane_states()
        self.assertEqual(loaded["%1"].command.state_code, 1)
        self.assertEqual(loaded["%1"].command.progress, 50)

    def test_save_and_load_client_state(self) -> None:
        store = self.make_store()
        client_state = ClientRenderState(
            client_tty="/tmp/client",
            visible_pane_id="%1",
            state_code=3,
            progress=0,
        )

        store.save_client_state(client_state)

        self.assertEqual(store.load_client_state("/tmp/client"), client_state)


if __name__ == "__main__":
    unittest.main()
