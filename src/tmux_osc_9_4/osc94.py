from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


OSC94_PREFIX = b"\x1b]9;4;"
BEL = b"\x07"
ST = b"\x1b\\"


class Osc94State(str, Enum):
    HIDDEN = "hidden"
    NORMAL = "normal"
    ERROR = "error"
    INDETERMINATE = "indeterminate"
    WARNING = "warning"


STATE_BY_CODE = {
    0: Osc94State.HIDDEN,
    1: Osc94State.NORMAL,
    2: Osc94State.ERROR,
    3: Osc94State.INDETERMINATE,
    4: Osc94State.WARNING,
}


@dataclass(frozen=True)
class Osc94Command:
    state_code: int
    progress: int
    raw: bytes
    terminator: bytes

    @property
    def state(self) -> Osc94State:
        return STATE_BY_CODE[self.state_code]

    @property
    def active(self) -> bool:
        return self.state_code != 0

    def encode(self, terminator: bytes | None = None) -> bytes:
        final_terminator = self.terminator if terminator is None else terminator
        return b"\x1b]9;4;" + f"{self.state_code};{self.progress}".encode("ascii") + final_terminator


def make_command(state_code: int, progress: int, terminator: bytes = BEL) -> Osc94Command:
    return Osc94Command(
        state_code=state_code,
        progress=progress,
        raw=b"",
        terminator=terminator,
    )


def parse_command(payload: bytes, raw: bytes, terminator: bytes) -> Osc94Command | None:
    try:
        state_text, progress_text = payload.decode("ascii").split(";", 1)
        state_code = int(state_text)
        progress = int(progress_text)
    except (UnicodeDecodeError, ValueError):
        return None

    if state_code not in STATE_BY_CODE:
        return None
    if progress < 0 or progress > 100:
        return None

    if state_code == 3 and progress != 0:
        return None

    return Osc94Command(state_code=state_code, progress=progress, raw=raw, terminator=terminator)


def extract_commands(data: bytes) -> list[Osc94Command]:
    commands: list[Osc94Command] = []
    cursor = 0

    while True:
        start = data.find(OSC94_PREFIX, cursor)
        if start < 0:
            break

        bel_index = data.find(BEL, start + len(OSC94_PREFIX))
        st_index = data.find(ST, start + len(OSC94_PREFIX))

        terminator_index: int | None = None
        terminator = b""
        if bel_index >= 0 and (st_index < 0 or bel_index < st_index):
            terminator_index = bel_index
            terminator = BEL
        elif st_index >= 0:
            terminator_index = st_index
            terminator = ST

        if terminator_index is None:
            break

        payload_start = start + len(OSC94_PREFIX)
        payload = data[payload_start:terminator_index]
        raw_end = terminator_index + len(terminator)
        raw = data[start:raw_end]

        command = parse_command(payload, raw, terminator)
        if command is not None:
            commands.append(command)

        cursor = raw_end

    return commands


class Osc94StreamParser:
    def __init__(self) -> None:
        self._buffer = bytearray()

    def feed(self, chunk: bytes) -> list[Osc94Command]:
        self._buffer.extend(chunk)
        commands: list[Osc94Command] = []
        cursor = 0

        while True:
            start = self._buffer.find(OSC94_PREFIX, cursor)
            if start < 0:
                if len(self._buffer) > len(OSC94_PREFIX):
                    tail = self._buffer[-len(OSC94_PREFIX) :]
                    self._buffer[:] = tail
                return commands

            bel_index = self._buffer.find(BEL, start + len(OSC94_PREFIX))
            st_index = self._buffer.find(ST, start + len(OSC94_PREFIX))

            terminator_index: int | None = None
            terminator = b""
            if bel_index >= 0 and (st_index < 0 or bel_index < st_index):
                terminator_index = bel_index
                terminator = BEL
            elif st_index >= 0:
                terminator_index = st_index
                terminator = ST

            if terminator_index is None:
                if start > 0:
                    del self._buffer[:start]
                return commands

            payload_start = start + len(OSC94_PREFIX)
            payload = bytes(self._buffer[payload_start:terminator_index])
            raw_end = terminator_index + len(terminator)
            raw = bytes(self._buffer[start:raw_end])
            command = parse_command(payload, raw, terminator)
            if command is not None:
                commands.append(command)

            del self._buffer[:raw_end]
            cursor = 0
