# tmux-osc-9-4

`tmux-osc-9-4` is a tmux plugin intended to make OSC `9;4` terminal progress indicators reliable across tmux panes, windows, sessions, and attached clients.

The underlying problem is that OSC `9;4` behaves like a single shared terminal progress slot. Applications can emit progress updates and clear events, but terminals do not track ownership. tmux adds another layer of complexity because visibility and passthrough depend on which pane or window a client is viewing.

This repository is intended to house a production-quality tmux plugin that:

- interprets OSC `9;4` correctly
- tracks progress state explicitly instead of assuming last-write-wins is good enough
- keeps visible progress in sync with pane/window/client focus
- avoids stale indicators when jobs finish off-screen
- includes a real test strategy, not just a demo script

## Goal

Build a tmux plugin that makes OSC `9;4` progress feel consistent and recoverable in the presence of:

- multiple panes producing progress
- pane and window switching
- multiple attached tmux clients
- pane exit or process crash
- nested tmux where practical

The plugin should preserve the original terminal behavior as much as possible while adding state reconciliation on top.

## OSC `9;4` model

The plugin must parse and understand at least these states:

- `OSC 9;4;0;0` = clear / hidden
- `OSC 9;4;1;N` = normal progress
- `OSC 9;4;2;N` = error
- `OSC 9;4;3;0` = indeterminate
- `OSC 9;4;4;N` = warning

The plugin should support both BEL and ST terminators and should preserve the original payload where possible when forwarding outward.

## Design principles

### 1. Explicit state beats implicit timing

Do not build this around a timer that periodically clears progress. The plugin should keep explicit state and only fall back to defensive clearing when it can no longer determine the correct visible state.

### 2. Track state at more than one level

At minimum, maintain state for:

- pane
- window
- client

Each pane can have an internal current progress state. Each client has a currently visible pane/window. The plugin must determine which pane's state should currently be rendered for each client.

### 3. One visible progress slot per client

The outer terminal typically exposes a single visible progress indicator per tab/window. The plugin should model visible progress as "one current effective state per attached client" and reconcile that effective state when focus changes.

### 4. Fail safe

If the plugin cannot determine which state should be visible, prefer clearing the indicator and optionally logging debug information rather than leaving stale or incorrect visible progress.

## Proposed architecture

### Input side

The plugin needs a way to observe OSC `9;4` emitted from applications running inside tmux panes.

The implementation should:

- detect OSC `9;4` sequences in pane output
- parse them into a structured representation
- associate the parsed sequence with the pane that emitted it
- update pane-local state

Suggested internal shape:

```text
PaneProgressState {
  active: boolean
  state: hidden | normal | error | indeterminate | warning
  percent?: number
  rawSequence: string
  updatedAt: monotonic timestamp
  generation: integer
}
```

### State store

Maintain:

- `pane_state[pane_id]`
- `window_active_panes[window_id]`
- `client_visible_pane[client_id]`
- `client_rendered_state[client_id]`

This should let the plugin answer:

- which pane last emitted progress
- which pane is currently visible to a given client
- what progress, if any, should be visible to that client now
- whether a newly observed clear belongs to the currently visible owner or just updates hidden pane state

### Reconciliation engine

The plugin should recompute visible progress on these events:

- pane emits OSC `9;4`
- pane/window/client focus changes
- client attaches or detaches
- pane exits
- window closes

Suggested reconciliation rule:

1. Find the pane currently visible to the client.
2. If that pane has active progress, render that pane's current state.
3. Otherwise, render hidden / clear.

This is intentionally conservative and easy to reason about.

Optional advanced behavior:

- configurable precedence when multiple panes in a window have active progress
- "restore hidden pane progress on refocus" behavior
- session-level aggregation mode

## Ownership model

The plugin should treat progress as scoped to the pane that emitted it.

That means:

- a pane that emits `indeterminate` owns its own state
- a later clear from that pane clears that pane's state
- a clear from one pane must not blindly clear another pane's visible state
- what the user sees depends on which pane/window the client is actively viewing

This is the key semantic improvement over naive last-writer-wins terminal behavior.

## tmux and passthrough behavior

The plugin should forward or emit tmux-compatible passthrough sequences correctly.

It should:

- preserve unrelated OSC/DCS traffic
- avoid interfering with non-`9;4` sequences
- use tmux passthrough only where required for the current client-facing output path

If nested tmux is supported, document the limits clearly.

## Expected user-visible behavior

### Pane switch

If pane A is showing progress and the user switches to pane B:

- pane A's state remains tracked internally
- the client-visible progress should be recomputed based on pane B
- if pane B has no progress, the plugin should clear the visible progress

If the user switches back to pane A later, pane A's active state can be restored visibly.

### Window switch

Same model as pane switch, but scoped to the active window for that client.

### Multiple attached clients

Each attached client may be viewing a different window or pane. The plugin should treat visible progress as client-specific even if the underlying pane state is shared.

### Pane exit / crash

If a pane exits while it has active progress state:

- remove pane-local state
- recompute visible state for any clients that were showing that pane
- clear if nothing else should be visible

## Configuration surface

Expose tmux options for at least:

- enable / disable plugin
- debug logging on / off
- hidden pane restore behavior
- precedence strategy for multiple active panes
- nested tmux handling mode

Keep defaults conservative and predictable.

## Test strategy

This project should include both unit tests and integration-style tests.

### Unit tests

Test parsing of:

- normal OSC `9;4` sequences
- BEL-terminated sequences
- ST-terminated sequences
- malformed payloads
- out-of-range percentages
- unsupported states

Test reconciliation logic for:

- start then clear in one pane
- multiple progress updates from the same pane
- clear from hidden pane
- pane switch before clear
- window switch before clear
- pane exit while active
- multiple clients viewing different panes

### Integration tests

Build a harness that simulates:

- pane output events
- focus changes
- client attach/detach
- pane destruction

Assert the exact emitted effective client-visible sequences.

The integration suite should prove:

- no stale progress remains after common focus changes
- hidden-pane clears do not incorrectly clear another pane's visible state
- switching back to an active pane restores the expected state
- simultaneous pane activity resolves deterministically

## Milestone plan

### Milestone 1: parser and state model

- create OSC `9;4` parser
- define pane/window/client state structures
- add unit tests for parsing and state transitions

### Milestone 2: reconciliation engine

- implement client-visible state reconciliation
- add tests for pane/window/client switching
- document the ownership model

### Milestone 3: tmux integration

- wire parser and reconciliation into tmux plugin hooks / event flow
- verify outward forwarding behavior
- ensure unrelated escape sequences are not broken

### Milestone 4: robustness

- handle pane exit, detached clients, and ambiguous states
- add debug logging and configuration options
- add integration tests for failure cases

### Milestone 5: polish

- write user-facing README examples
- document limitations and expected behavior
- validate installation flow and plugin manager compatibility

## AI agent build brief

Use this repository to implement a production-quality tmux plugin based on the architecture above.

Requirements:

- build the plugin, not just a prototype
- write tests first or alongside implementation
- keep the state model explicit and explain it in code where needed
- preserve unrelated terminal escape behavior
- fail safe when ownership is ambiguous

Deliverables:

- plugin source
- tests
- installation/configuration instructions
- architecture notes
- documented limitations

## Known caveats

Even with a plugin, OSC `9;4` remains a single visible progress channel per terminal client. The plugin can make this much more coherent, but it cannot create true process-native ownership in terminals that do not provide it.
