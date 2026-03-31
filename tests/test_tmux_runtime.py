from __future__ import annotations

import unittest
from unittest.mock import patch

from tmux_osc_9_4.tmux_runtime import TmuxRuntime


class TmuxRuntimeTests(unittest.TestCase):
    def test_write_to_client_tty_handles_partial_writes(self) -> None:
        runtime = TmuxRuntime()

        with patch("os.open", return_value=123), patch("os.close") as close_mock, patch(
            "os.write", side_effect=[2, 2]
        ) as write_mock:
            wrote = runtime.write_to_client_tty("/tmp/client", b"abcd")

        self.assertTrue(wrote)
        self.assertEqual(write_mock.call_count, 2)
        close_mock.assert_called_once_with(123)

    def test_write_to_client_tty_handles_missing_tty(self) -> None:
        runtime = TmuxRuntime()

        with patch("os.open", side_effect=OSError("missing")):
            wrote = runtime.write_to_client_tty("/tmp/client", b"abcd")

        self.assertFalse(wrote)


if __name__ == "__main__":
    unittest.main()
