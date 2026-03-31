from __future__ import annotations

import unittest

from tmux_osc_9_4.osc94 import Osc94State, Osc94StreamParser, extract_commands


class Osc94ParsingTests(unittest.TestCase):
    def test_extracts_bel_terminated_command(self) -> None:
        commands = extract_commands(b"hello\x1b]9;4;3;0\x07world")
        self.assertEqual(len(commands), 1)
        self.assertEqual(commands[0].state, Osc94State.INDETERMINATE)
        self.assertEqual(commands[0].progress, 0)

    def test_extracts_st_terminated_command(self) -> None:
        commands = extract_commands(b"\x1b]9;4;1;42\x1b\\")
        self.assertEqual(len(commands), 1)
        self.assertEqual(commands[0].state, Osc94State.NORMAL)
        self.assertEqual(commands[0].progress, 42)

    def test_ignores_invalid_state_code(self) -> None:
        commands = extract_commands(b"\x1b]9;4;9;10\x07")
        self.assertEqual(commands, [])

    def test_ignores_invalid_progress(self) -> None:
        commands = extract_commands(b"\x1b]9;4;1;101\x07")
        self.assertEqual(commands, [])

    def test_ignores_invalid_indeterminate_progress(self) -> None:
        commands = extract_commands(b"\x1b]9;4;3;1\x07")
        self.assertEqual(commands, [])

    def test_stream_parser_handles_split_sequences(self) -> None:
        parser = Osc94StreamParser()
        self.assertEqual(parser.feed(b"\x1b]9;4;"), [])
        commands = parser.feed(b"2;0\x07")
        self.assertEqual(len(commands), 1)
        self.assertEqual(commands[0].state, Osc94State.ERROR)
        self.assertEqual(commands[0].progress, 0)

    def test_stream_parser_handles_noise_before_sequence(self) -> None:
        parser = Osc94StreamParser()
        commands = parser.feed(b"noise\x1b]9;4;0;0\x07")
        self.assertEqual(len(commands), 1)
        self.assertEqual(commands[0].state, Osc94State.HIDDEN)


if __name__ == "__main__":
    unittest.main()

