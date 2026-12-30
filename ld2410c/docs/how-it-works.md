# How ld2410c works

## What it does

An event-driven `source` node that sets up an HLK-LD2410C radar over a UART and turns its binary reports into messages.
The user's view is in the bundle README, [`ld2410c/README.md`](../ld2410c/README.md).

It's the example to copy for a device on a UART that has to be both talked to and listened to, in a binary protocol.
For a device that only sends lines of text, the built-in [uart in](https://docs.thingstudio.net/nodes/uart-in/) and a
function node are enough.

## The files

| File | Job | User guide |
|---|---|---|
| `ld2410c.node.json` | the descriptor: an event source, its output, the UART, when to send, the sensor's settings, and a `nodeId` for the status dot | *Writing custom nodes*, "The descriptor", "Sharing a config", "Event-driven sources" |
| `ld2410c.compile.py` | checks the UART and the settings, claims the pins, and turns the two lists of sensitivities into numbers | *Writing custom nodes*, "Compile time" |
| `ld2410c.node.py` | builds the UART, decides which reports become messages, and turns failures into a status and one console line | *Writing custom nodes*, "Event-driven sources", "Pins and buses", "Cleanup", "Errors" |
| `lib/ld2410c.py` | the protocol: splitting bytes into frames, reading them, and the set-up conversation | *Writing custom nodes*, "Bundles", "Your own libraries", "Don't block" |
| `examples/` | the test flow, and the table for choosing sensitivities | *Writing flows with an AI assistant*, "The flow file" |

Development only: `THINGSTUDIO_VERSION`, `package.json`, `docs/`, and `test/`, with the simulated sensor in
`test/sensor_model.py`.

## Walkthrough

**The descriptor.** `"eventSource": true` because the sensor decides when there is something to say, so there is no
`intervalMs`. The output's type is `bool`: presence is in `payload`, and everything else rides along under its own name
(*Node conventions*, "The message"). `visibleWhen` hides the five settings until they are wanted.

**The compile hook.** The user types sensitivities as `50, 50, 40, ...`. The hook checks them where the user can see the
message, and returns the numbers as an extra property, `want`, so the board has no text to parse. With the settings left
alone there is no `want`, and the Python reads it with `properties.get('want')`: a property the hook returns as `None`
doesn't reach the node at all, found from the compiled flow (`thingstudio-compile --out`).

**The node's Python.** `wait()` is a loop with two steps: `start` when there's no set-up sensor, then `report` until
one is due. `emit()` hands over the message `wait()` made. A failure in either step reports itself, drops the sensor,
and goes back to the top. Nothing raises, since an error would stop the flow's chain ("Errors").

**The library.** Bytes arrive in any pieces, so `Frames` keeps what it has until a whole frame is there:

```python
if size <= LONGEST and len(buf) < end + 4:
    self._buf = buf[start:]
    return None
if buf[end:end + 4] != (COMMAND_TAIL if answer else REPORT_TAIL):
    self._buf = buf[start + 1:]
    continue
```

A header counts only if the right tail is where the length says. If not, the search goes on one byte later, so a lost
byte costs one report. `LONGEST` stops a damaged length from holding everything up.

`_ask` sends a command and waits for its own answer, in a fixed number of 10 ms sleeps ("Don't block"). It never calls
`read()` without `any()` first, so it can't wait inside the UART either.

## Design decisions

- **One node that owns the UART,** not a parser behind **uart in**. The gate energies come only after a command, and the
  sensor forgets that command at every power cut, so whatever reads the reports must also be able to send. The hook
  refuses any other node on the same UART.
- **The whole reading in every message.** `payload` answers the usual question, and nothing the sensor says is thrown
  away. **send** decides how often, so that a light switch isn't sent ten messages a second.
- **`None`, not a stale number.** The sensor leaves an old distance in its reports when that target has gone. The node
  drops it.
- **Settings are left alone unless asked, and written only when they differ.** They live in the sensor's flash, which
  wears, and a flow is redeployed often. After writing, the node reads them back.
- **Failures name the wire.** If reports arrive but no answers do, only the wire to the sensor's RX can be wrong, and the
  message says which GPIO that is.
- **The UART, within what's documented.** *UART* says `runtime.shared('uart', 1)` raises `KeyError` if no node in the
  flow uses that UART. A custom node that picks the UART doesn't count: at ThingStudio v0.18.0 nothing builds it, checks
  it or claims its pins unless a built-in node uses it too. So the node builds it with the four-argument
  `runtime.shared`, and the hook makes the checks and claims. The settings tuple is the one a **uart in** flow's
  compiled code shows; the guide doesn't give it. The request is
  `docs/core-requests/2026-12-24-uart-for-custom-nodes.md`.
- **Not in the node:** the sensor's own noise calibration, gate size, baud rate and Bluetooth. Each is done once per
  sensor, two of them need a restart, and Hi-Link's app does them.

## Testing

Three levels, as `docs/testing-custom-nodes.md` in the repository describes:

1. **Compile** (`test/compile_test.py`): the examples, each way of sending, three kinds of board, every error and
   warning the hook gives, and the claimed pins.
2. **Off the board**, under the MicroPython unix port and Python 3:
   - `test/vectors_test.py` runs the library against `docs/vectors/frames.json`, which has the manual's own example
     frames, then cuts a report at every byte, loses a byte, and feeds it noise.
   - `test/node_test.py` runs `ld2410c.node.py` against a simulated sensor on a simulated clock: messages, settings, and
     each failure with its exact line and its recovery. Minutes of waiting take no time, and a wait that never sleeps
     would hang the test.
3. **On a board:** not done yet. The runbook is in the latest briefing.

The simulated sensor does what `docs/SPEC.md` says, so it can't show that the manual is right.

## Making your own from this

For another device with a binary protocol on a UART:

1. Copy the bundle folder and rename the files, the `type`, the library and the messages. Two bundles can't have a
   library of the same name.
2. Write the protocol down first, as in `docs/SPEC.md`, with the manual's example bytes as vectors.
3. Change `Frames` for your headers, lengths and tails, or checksum. Keep the rule that a frame isn't believed until
   its end checks out.
4. Keep `wait()`'s shape: start, report, and one place for failures.
5. Keep the hook's UART checks and claims until the core request is answered.
