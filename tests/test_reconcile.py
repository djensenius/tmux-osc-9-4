from __future__ import annotations

import unittest

from tmux_osc_9_4.osc94 import Osc94Command
from tmux_osc_9_4.reconcile import PaneProgressState, prune_missing_panes, visible_command_for_client


class ReconcileTests(unittest.TestCase):
    def test_visible_command_uses_visible_pane_state(self) -> None:
        command = Osc94Command(state_code=3, progress=0, raw=b"", terminator=b"\x07")
        pane_states = {"%1": PaneProgressState(pane_id="%1", command=command, generation=1)}

        visible = visible_command_for_client("%1", pane_states)

        self.assertEqual(visible, command)

    def test_hidden_or_missing_pane_returns_none(self) -> None:
        pane_states = {"%1": PaneProgressState(pane_id="%1", command=None, generation=1)}

        self.assertIsNone(visible_command_for_client("%1", pane_states))
        self.assertIsNone(visible_command_for_client("%2", pane_states))
        self.assertIsNone(visible_command_for_client(None, pane_states))

    def test_prune_missing_panes_removes_stale_state(self) -> None:
        command = Osc94Command(state_code=1, progress=10, raw=b"", terminator=b"\x07")
        pane_states = {
            "%1": PaneProgressState(pane_id="%1", command=command, generation=1),
            "%2": PaneProgressState(pane_id="%2", command=None, generation=1),
        }

        pruned = prune_missing_panes(pane_states, {"%2"})

        self.assertEqual(set(pruned.keys()), {"%2"})


if __name__ == "__main__":
    unittest.main()
