#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from tmux_osc_9_4.manager import Osc94Manager
from tmux_osc_9_4.osc94 import Osc94StreamParser
from tmux_osc_9_4.state_store import StateStore
from tmux_osc_9_4.tmux_runtime import TmuxRuntime


PANE_ID_PATTERN = re.compile(r"^%?\d+$")


def normalize_pane_id(pane_id: str) -> str:
    if PANE_ID_PATTERN.match(pane_id) is None:
        raise SystemExit(f"Invalid pane id: {pane_id}")
    if pane_id.startswith("%"):
        return pane_id
    return f"%{pane_id}"


def build_manager(state_dir: Path) -> Osc94Manager:
    return Osc94Manager(runtime=TmuxRuntime(), store=StateStore(state_dir))


def command_sync(args: argparse.Namespace) -> int:
    build_manager(args.state_dir).sync()
    return 0


def command_observe(args: argparse.Namespace) -> int:
    pane_id = normalize_pane_id(args.pane_id)

    parser = Osc94StreamParser()
    manager = build_manager(args.state_dir)

    while True:
        chunk = sys.stdin.buffer.read1(4096)
        if not chunk:
            break

        for command in parser.feed(chunk):
            manager.record_command(pane_id, command)

    return 0


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state-dir", type=Path, required=True)

    subparsers = parser.add_subparsers(dest="command", required=True)

    sync = subparsers.add_parser("sync")
    sync.set_defaults(func=command_sync)

    observe = subparsers.add_parser("observe")
    observe.add_argument("--pane-id", required=True)
    observe.set_defaults(func=command_observe)

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    args.state_dir.mkdir(parents=True, exist_ok=True)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
