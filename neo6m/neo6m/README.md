# NEO-6M GPS node for ThingStudio

One node, **gps fix** (`neo6m/gps_fix`): it reads the lines a GPS receiver sends and gives you one message per position,
plus a true or false when the fix is gained or lost. It's written for the u-blox NEO-6M, and reads the standard NMEA
sentences (RMC and GGA) that most GPS receivers send.

## What you need

- **The ThingStudio App, with these specs:** `flow-file` 1.0, `library-format` 1.0, `node-descriptor` 2.1, `runtime-api` 1.0. The set depends on these, not on a
  ThingStudio release ([*Publishing add-ons*, "`requires`"](https://docs.thingstudio.net/publishing-add-ons/#requires)).
  `thingstudio-compile --spec-versions` prints the specs a build has. ThingStudio Web has no custom nodes.
- **The built-in [uart in](https://docs.thingstudio.net/nodes/uart-in/) node**, in ThingStudio from v0.18.0. The set is
  tested with v0.18.0.
- **A NEO-6M breakout**, its antenna, and a board with a free UART.

### Wiring

| GPS | Board |
|---|---|
| VCC | 3V3, or what your breakout's maker says: the NEO-6M itself runs at 2.7 to 3.6 V, and some breakouts have a regulator |
| GND | GND |
| TX | the UART's **rx pin** |
| RX | the UART's **tx pin** (only needed to send the GPS commands, but the UART settings ask for a pin) |

## Install

1. Copy this whole folder into `~/.thingstudio/custom-nodes/`.
2. In the editor, click **Reload custom nodes**. **gps fix** appears under **hardware**.

## Use

The quickest start is `examples/gps-debug.flow.json`. To build your own, wire **uart in → gps fix**:

1. In **uart in**, add a [UART](https://docs.thingstudio.net/nodes/uart/) with your pins at 9600 baud, the NEO-6M's
   default. Set its **receive buffer** to 1024: the GPS sends a burst every second.
2. Leave **send** on `one message per line`.
3. Wire **gps fix**'s first output to whatever wants the position.

The antenna needs a view of the sky. From cold, the first fix takes from half a minute to several minutes.

**Input:** one line of NMEA text in `payload`.

**Output 1, `fix`:** one message for each position the GPS works out, once a second by default. Nothing is sent without
a valid fix.

| Field | Value |
|---|---|
| `payload` | `{'lat': 51.4769, 'lon': -0.0005}`: decimal degrees, south and west negative |
| `altitude` | metres above mean sea level |
| `speed` | km/h over the ground |
| `course` | degrees from true north |
| `satellites` | satellites used, 0 to 12 |
| `hdop` | horizontal dilution of precision: lower is better |
| `quality` | 1 a GPS fix, 2 a differential fix, 6 dead reckoning (an estimate after the signal went) |
| `time` | UTC, as `'2026-12-22T11:15:00Z'` |
| `topic` | the input message's `topic` |

Any field but `payload` and `topic` can be `None` when the GPS leaves it blank, as it can `course` when you aren't
moving: check before you do sums with it.

**Output 2, `has_fix`:** `true` when the fix is gained, `false` when it's lost, and one of them for the first complete
reading after the flow starts.

**Properties:** none to set. (`node id` is filled in by ThingStudio.)

## Behaviour and failures

The GPS describes each instant in several sentences. The node pairs the RMC (date, speed, course) and the GGA
(altitude, satellites, HDOP) that carry the same time, and sends one message for the pair. A line whose checksum is
wrong is dropped, so a glitch costs one position, never a wrong one.

The status dot shows **connected** when good sentences arrive, and **error** with one console line when they don't. It
recovers by itself, with no redeploy:

| Message | What to do |
|---|---|
| `gps fix: the last 20 lines were not NMEA sentences -- check the baud rate (a NEO-6M starts at 9600) and that the GPS's TX goes to the board's RX pin` | Something arrives, but it isn't NMEA text. Usually the baud rate. |
| `gps fix: no GGA sentence in the last 60 sentences -- the node needs both RMC and GGA: turn them on in the receiver` (or `no RMC sentence`, `no RMC or GGA sentence`, `no RMC and GGA with the same time`) | The receiver has been set up not to send one of them. Turn it back on, or restore the receiver's defaults. |

This one is a node error, and stops the chain until the next deploy, because it needs a change to the flow:

| Message | What to do |
|---|---|
| `gps fix: the payload must be one line of text, got bytes -- set "send" on the uart in node to one message per line` | Do as it says. |

**No messages, and the dot never shows connected:** nothing is arriving. The node only runs when a line does, so it
can't report a GPS that's unplugged. Check the power, and that TX and RX aren't swapped. To catch it in a flow, note the
time of each fix in one function node, and check it from a timer in another:

```python
import time
flow.set('gpsAt', time.ticks_ms())
return msg
```

```python
import time
at = flow.get('gpsAt', None)
msg['payload'] = at is None or time.ticks_diff(time.ticks_ms(), at) > 10000
return msg
```

The second gives `True` when there has been no fix for 10 seconds.

## Example flows

- `examples/gps-debug.flow.json` (kitchen-sink board): a GPS on UART 1, its TX to GPIO 7 and RX to GPIO 10. The console
  shows `false` at first, then `true` and a position every second once there's a fix. For another board, change the
  UART's pins.
- `examples/gps-selftest.flow.json` (any board, no GPS): made-up lines go through the node. The console shows one
  `false` and one `true`, and `PASS` with a position twice, every 3 seconds.

## For flow authors and LLMs

For writing a flow file by hand or with an AI assistant. A flow file gives each node the `type` shown here, exactly
as written, and its properties by the names below. The file's own shape is in the user guide, [Writing flows with an
AI assistant](https://docs.thingstudio.net/ai-authoring/), "The flow file". Check a flow with `thingstudio-compile`
([Check a flow without the editor](https://docs.thingstudio.net/check-a-flow/)), passing this set's folder with
`--custom-nodes`.

<!-- flow-reference: generated by docs/make-flow-blocks.py from the descriptors in this folder. Don't edit by hand: change the descriptor and run it. -->

### gps fix: `neo6m/gps_fix`

Kind: transform. Inputs: `line` (any). Outputs: `fix` (any), `has_fix` (bool).

| Property | Kind | Default | Allowed |
|---|---|---|---|
| `nodeId` | nodeId | `""` |  |

<!-- flow-reference: end -->

**Start from** `examples/gps-debug.flow.json`, for the kitchen-sink board: a UART config, `uart_in`, `gps fix` and two
debug nodes. Every example compiles clean in this set's tests.

**Easy to get wrong:**

- `gps fix` doesn't open the UART. It needs a `thingstudio/uart_in` node with `mode` `lines`, and that node needs a
  `thingstudio/config/uart` config. The compile accepts `mode` `bytes`, and the node then fails on the board.
- The position is a dict: `msg['payload']['lat']`. Altitude, speed and the rest are beside the payload:
  `msg['speed']`. They can be `None`.
- Leave `nodeId` out of the flow file.
- Output 0 is the fix, output 1 is the true or false.

## Limits

- **Not yet run with a GPS.** Tested off the board with sentences in the layout u-blox documents.
- **About a metre of rounding.** Most boards hold 32-bit floats, which round a position by up to a metre or so.
  The GPS itself is less exact than that.
- **It doesn't configure the GPS.** To change its rate or its sentences, send commands with a
  [uart out](https://docs.thingstudio.net/nodes/uart-out/) node on the same UART, with **end with** set to `\r\n`.
- **It doesn't set the board's clock,** and gives no list of the satellites in view.

## Licence

[Apache License 2.0](https://github.com/mkarliner/ThingStudioExtras/blob/main/LICENSE), copyright 2026 Mike Karliner. The add-on zip carries it as `LICENSE`.
