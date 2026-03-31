from __future__ import annotations

import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts.plugin import main


class PluginCliTests(unittest.TestCase):
    def test_numeric_pane_id_is_normalized(self) -> None:
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)

        with mock.patch("scripts.plugin.build_manager") as build_manager:
            manager = build_manager.return_value
            with mock.patch("sys.stdin", new=io.TextIOWrapper(io.BytesIO(b"\x1b]9;4;1;50\x07"))):
                main(["--state-dir", str(Path(temp_dir.name)), "observe", "--pane-id", "12"])

        manager.record_command.assert_called_once()
        pane_id, command = manager.record_command.call_args.args
        self.assertEqual(pane_id, "%12")
        self.assertEqual(command.state_code, 1)
        self.assertEqual(command.progress, 50)

    def test_invalid_pane_id_is_rejected(self) -> None:
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)

        with self.assertRaises(SystemExit) as error:
            main(["--state-dir", str(Path(temp_dir.name)), "observe", "--pane-id", "pane-1"])

        self.assertIn("Invalid pane id", str(error.exception))


if __name__ == "__main__":
    unittest.main()
