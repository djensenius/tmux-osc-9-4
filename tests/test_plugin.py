from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.plugin import main


class PluginCliTests(unittest.TestCase):
    def test_invalid_pane_id_is_rejected(self) -> None:
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)

        with self.assertRaises(SystemExit) as error:
            main(["--state-dir", str(Path(temp_dir.name)), "observe", "--pane-id", "pane-1"])

        self.assertIn("Invalid pane id", str(error.exception))


if __name__ == "__main__":
    unittest.main()

