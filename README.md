# tmux-osc-9-4

`tmux-osc-9-4` is a tmux plugin that makes OSC `9;4` terminal progress indicators behave more predictably inside tmux.

Instead of letting progress become a single shared, last-writer-wins slot, the plugin tracks state per pane and reconciles what each attached tmux client should see based on its currently visible pane.

## What it does

- parses OSC `9;4` progress sequences emitted by applications running inside tmux panes
- tracks progress ownership per pane instead of globally
- recomputes visible progress when panes, windows, or attached clients change
- clears stale progress when the visible pane has no active indicator
- preserves the original observed OSC sequence when possible, including BEL vs ST terminators

The result is a conservative model that favors correctness over cleverness: each tmux client sees the progress for the pane it is actively viewing, or no progress at all.

## Supported OSC `9;4` states

- `OSC 9;4;0;0` - clear / hidden
- `OSC 9;4;1;N` - normal progress
- `OSC 9;4;2;N` - error
- `OSC 9;4;3;0` - indeterminate
- `OSC 9;4;4;N` - warning

Both BEL and ST terminators are supported.

## How it works

The plugin installs a `pipe-pane -o` observer for each tmux pane. That observer watches pane output, extracts OSC `9;4` sequences, and records pane-local progress state in a filesystem-backed store.

On pane switches, window switches, client attach/detach, pane creation, or pane exit, the plugin runs a sync step that:

1. asks tmux which panes and clients currently exist
2. removes state for panes or clients that no longer exist
3. finds the visible pane for each attached client
4. emits the correct progress sequence, or a clear, directly to that client's tty

This means a clear from a hidden pane only clears that pane's own state. It does not blindly clear progress being shown for another visible pane.

## Installation

### TPM

Add this to `~/.tmux.conf`:

```tmux
set -g @plugin 'djensenius/tmux-osc-9-4'
```

Then install with TPM as usual.

### Manual

Clone the repository somewhere tmux can access it, then source the plugin entrypoint from your tmux config:

```tmux
run-shell '/path/to/tmux-osc-9-4/tmux-osc-9-4.tmux'
```

Reload tmux config or restart tmux after installing.

## Configuration

The currently supported tmux options are:

```tmux
set -g @osc94_enabled 'on'
set -g @osc94_state_dir '~/.local/state/tmux-osc-9-4'
set -g @osc94_python_bin 'python3'
```

### Options

- `@osc94_enabled`: enable or disable the plugin logic
- `@osc94_state_dir`: directory used for pane/client state files
- `@osc94_python_bin`: Python interpreter used to run the observer and sync commands

Defaults are installed automatically by `scripts/bootstrap.sh`.

## Expected behavior

### Pane switch

If pane A has active progress and you switch to pane B:

- pane A keeps its tracked state
- the client-visible progress is recomputed for pane B
- if pane B has no active progress, the visible indicator is cleared

Switching back to pane A restores pane A's tracked progress.

### Window switch

Window switches behave the same way as pane switches: the visible pane for that client wins.

### Multiple attached clients

Each tmux client is reconciled independently. Two attached clients can see different effective progress if they are focused on different panes.

### Pane exit

If an active pane exits, its state is removed and any affected clients are recomputed immediately.

## Limitations

- OSC `9;4` is still only one visible progress slot per outer terminal client
- the plugin improves ownership and reconciliation, but it cannot create true process-native terminal ownership
- nested tmux setups are best-effort; the plugin is primarily designed for ordinary tmux-client-to-terminal usage
- only OSC `9;4` is interpreted; unrelated escape sequences are ignored

## Development

This repository uses Python's built-in `unittest` test suite.

Run tests with:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Architecture notes

The core pieces are:

- `src/tmux_osc_9_4/osc94.py` for parsing OSC `9;4`
- `src/tmux_osc_9_4/reconcile.py` for pane-visible reconciliation rules
- `src/tmux_osc_9_4/manager.py` for sync and client emission
- `src/tmux_osc_9_4/state_store.py` for locked, atomic state persistence
- `src/tmux_osc_9_4/tmux_runtime.py` for tmux queries and tty writes

The implementation intentionally uses a fail-safe approach: if it cannot determine the correct visible state, it prefers emitting a clear rather than leaving stale progress behind.
