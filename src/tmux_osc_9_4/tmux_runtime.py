from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass


@dataclass(frozen=True)
class TmuxClient:
    client_tty: str
    visible_pane_id: str | None


class TmuxRuntime:
    def list_clients(self) -> list[TmuxClient]:
        output = self._run_tmux("list-clients", "-F", "#{client_tty}|#{pane_id}")
        clients: list[TmuxClient] = []
        for line in output.splitlines():
            if not line:
                continue
            client_tty, visible_pane_id = line.split("|", 1)
            clients.append(TmuxClient(client_tty=client_tty, visible_pane_id=visible_pane_id or None))
        return clients

    def list_pane_ids(self) -> list[str]:
        output = self._run_tmux("list-panes", "-a", "-F", "#{pane_id}")
        return [line for line in output.splitlines() if line]

    def write_to_client_tty(self, client_tty: str, payload: bytes) -> bool:
        try:
            fd = os.open(client_tty, os.O_WRONLY | os.O_NOCTTY)
        except OSError:
            return False

        try:
            total_written = 0
            while total_written < len(payload):
                written = os.write(fd, payload[total_written:])
                if written <= 0:
                    return False
                total_written += written
        except OSError:
            return False
        finally:
            os.close(fd)

        return True

    def _run_tmux(self, *args: str) -> str:
        completed = subprocess.run(
            ["tmux", *args],
            check=True,
            capture_output=True,
            text=True,
        )
        return completed.stdout
