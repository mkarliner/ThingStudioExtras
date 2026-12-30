# LD2410C nodes for ThingStudio

One node, **ld2410c** (`ld2410c/ld2410c`): tells you whether someone is in front of an HLK-LD2410C radar, even sitting
still, whether they are moving, and how far away they are. Use it to switch a light, or to see what the radar sees in
each slice of its range.

## What you need

- **The ThingStudio App, with these specs:** `node-descriptor` 2.1, `runtime-api` 1.0, `node-compile-context` 1.0, `library-format` 1.0, `flow-file` 1.0. The set depends on these, not on a ThingStudio release
  ([*Publishing add-ons*, "`requires`"](https://docs.thingstudio.net/publishing-add-ons/#requires)); it is tested with
  ThingStudio v0.18.0. `thingstudio-compile --spec-versions` prints the specs a ThingStudio build has
  ([*Check a flow without the editor*](https://docs.thingstudio.net/check-a-flow/), "Options"). ThingStudio Web has no
  custom nodes.
- **A board with a free UART.** On the ESP32 family that is UART 1, or UART 2 where the chip has one. Checked with the
  compile tests for the kitchen-sink board (ESP32-C3), the ESP32 and the Pico.
- **An HLK-LD2410C**, with that name printed on it. The LD2410 and LD2410B are close relations, not tested. The LD2420,
  LD2412 and LD2450 look similar and speak different protocols: this node doesn't work with them.
- **A 5 V supply** for the sensor that can give 200 mA. The board's 5V pin does when it's on USB.

## Install

1. Copy this whole folder into `~/.thingstudio/custom-nodes/`.
2. In the editor, click **Reload custom nodes**. **ld2410c** appears under **hardware**.

## Use

**Wire it.** TX goes to RX, and RX to TX:

| Sensor pin | Board |
|---|---|
| VCC | 5V, not 3V3 |
| GND | GND |
| TX | the UART's **rx pin** |
| RX | the UART's **tx pin** |
| OUT | leave unconnected: its state comes over the UART |

The sensor's TX is 3.3 V, so it is safe on an ESP32 or Pico pin.

The quickest start is `examples/presence-test.flow.json`, for the kitchen-sink board with the sensor's TX on GPIO 4 and
its RX on GPIO 5. Open it, pick your board, check the pins in the UART settings, and deploy.

To build your own, drop an **ld2410c** node on the canvas and add a UART with **+** (see
[UART](https://docs.thingstudio.net/nodes/uart/)). Set its **baud rate to 256000**: a new UART starts at 9600.

**Input:** none: it's a source.

**Output:** one message each time **send** says so, with the whole reading:

| Field | Value |
|---|---|
| `payload` | `True` when someone is there, moving or still; `False` when not |
| `topic` | `''` |
| `state` | `'none'`, `'moving'`, `'still'` or `'both'` |
| `distance` | the sensor's overall distance to whoever it sees, in cm; `None` when there's no one |
| `movingDistance`, `stillDistance` | the distance to the moving and to the still target, in cm; `None` when there isn't one |
| `movingEnergy`, `stillEnergy` | how strong each target is, 0 to 100 |
| `movingGates`, `stillGates` | the energy in each gate, 0 to 100: nine numbers each, gate 0 (nearest) to gate 8 |
| `light` | the sensor's own light reading, 0 (dark) to 255; `None` if it doesn't send one |
| `out` | the state of the sensor's OUT pin, `True` for high; `None` if it doesn't send one |
| `sensor` | what the sensor is and how it's set, read when the flow starts: `firmware`, `gateCm` (75 or 20), `movingGate`, `stillGate`, `holdS`, `movingSensitivity` (nine), `stillSensitivity` (nine) |

A plain **debug** node prints only `payload`: turn on its **full message** to see the rest. To send a distance on, use
a [function](https://docs.thingstudio.net/nodes/function/) node: `msg['payload'] = msg['distance']`, then `return msg`.

**Properties:**

| Property | Default | What it does |
|---|---|---|
| **UART** | none | The UART the sensor is wired to. Required, and nothing else can use it. |
| **send** | when someone arrives or leaves | When to send a message: when presence changes; when `state` changes; the latest reading at an interval; or every report, about ten a second. One is always sent when the flow starts, and after the sensor comes back from a failure. |
| **every (ms)** | 1000 | For the interval: 100 ms or more. |
| **sensor settings** | leave them as they are | **Set them here** shows the five below and gives them to the sensor when the flow starts. |
| **furthest moving gate** | 8 | Ignore movement beyond this gate, 2 to 8. |
| **furthest still gate** | 8 | Ignore someone still beyond this gate, 2 to 8. |
| **hold time (s)** | 5 | How long the sensor goes on reporting presence after it last saw someone. |
| **moving sensitivity, gates 0-8** | blank | Nine thresholds, 0 to 100. Blank leaves them as they are. |
| **still sensitivity, gates 2-8** | blank | Seven thresholds, 0 to 100: the sensor doesn't let gates 0 and 1 be set. Blank leaves them as they are. |

The sensor keeps its settings without power, and any that another program or Hi-Link's phone app gave it. The node
writes only the ones that differ, then reads them back.

**Gates and sensitivity.** The sensor divides its range into nine slices, or gates, of 75 cm: gate 0 is 0 to 75 cm,
gate 1 is 75 to 150 cm, and so on. A gate counts when its energy is above its threshold, so a **lower** threshold is
**more** sensitive, and 100 turns the gate off. The factory's are 50, 50, 40, 30, 20, 15, 15, 15, 15 for moving and
40, 40, 30, 30, 20, 20, 20 for still, gates 2 to 8.

To choose them, deploy `examples/gate-table.flow.json` and leave the room empty: each gate's threshold should be
above what the table shows. Then sit where you want to be seen, and it should be below.

## Behaviour and failures

When the flow starts, the node reads the sensor's firmware and settings, changes the settings if asked, and turns on
its *engineering* reports, which carry the gate energies and light. That takes under a second, or a second or two when
the sensor is still starting.

The status dot shows **connected** once reports arrive. A failure sets the dot, prints one line to the console, and
sends nothing: the last message you had stands. The node goes back to the start and tries again every 5 seconds, so a
sensor that's plugged in or fixed later is picked up without a redeploy.

| Dot | Console | What happened, and what to do |
|---|---|---|
| disconnected | `ld2410c: no reply from the sensor on UART <n> -- check its 5 V supply, that its TX goes to GPIO <rx> and its RX to GPIO <tx>, and the UART's baud rate (now <baud>; the sensor's is 256000 unless it was changed)` | Nothing understandable arrives. Most often TX and RX are swapped, or the baud rate is still 9600. |
| error | `ld2410c: the sensor on UART <n> sends reports but doesn't answer commands -- check the wire from GPIO <tx> to its RX` | One of the two wires works. Check the other. |
| error | `ld2410c: the sensor on UART <n> stopped partway through its set-up (<step>: <reason>) -- trying again every 5 s; if it keeps failing, power-cycle it` | It answered, then didn't, or refused a command. A loose wire, a weak supply, or old firmware. |
| error | `ld2410c: the sensor on UART <n> didn't keep its new settings (they read back different) -- power-cycle it; if it keeps failing, set 'sensor settings' to leave them as they are` | It accepted the settings and still has others. |
| error | `ld2410c: the sensor on UART <n> went back to basic reports, so it has restarted -- setting it up again; if this repeats, check that its 5 V supply can give 200 mA` | It lost power for a moment. The node sets it up again at once. |
| disconnected | `ld2410c: no reports from the sensor on UART <n> for 2 s -- check its 5 V supply and its wiring` | It was working and went quiet: unplugged, or unpowered. |

The compile refuses the node, naming it, when:

| Message | What to do |
|---|---|
| `ld2410c has no UART. Pick one, or add one with +.` | Pick the sensor's UART. |
| `UART <n> has no TX pin set -- set it in the UART settings` (or `RX`) | Set both pins. |
| `UART <n> has TX and RX both on GPIO <p> -- they need a pin each` | Set two different pins. |
| `UART 0 can't be used on <board>: it carries the link to ThingStudio -- use UART 1` | Change **UART** in the UART settings. |
| `<board> has no UART a flow can use yet` | Use another board. |
| `UART <n> must have 8 data bits, no parity and 1 stop bit: the LD2410C has no other setting` | Put those back to their defaults. |
| `UART <n> has an RTS or CTS pin set -- leave both blank: the LD2410C has neither` | Clear both. |
| `UART <n> is also used by node <id>: the sensor needs a UART to itself` | Move the other node to another UART. |
| `two UART settings both say UART <n>, and node <id> uses the other -- give one of them another UART` | Change one of the UART numbers. |
| `furthest moving gate must be a whole number from 2 to 8, got <value>` (also `furthest still gate`, `hold time`, `every (ms)`, each with its own range) | Correct the value. |
| `moving sensitivity must be 9 whole numbers from 0 to 100 with commas between, for gates 0 to 8, got "<text>"` (or `still sensitivity must be 7 …, for gates 2 to 8`) | Correct the list, or leave it blank. |
| `GPIO <p>: <node> sets it up as …, but <ld2410c node> already has it as UART <n> TX. …` | Move the other node to a free pin. |

It warns `UART <n> is set to <baud> baud, and an LD2410C uses 256000 unless you have changed it in the sensor` for any
other baud rate, and `sends its readings nowhere: wire its output to something` when the output isn't wired.

## Example flows

Both are for the kitchen-sink board, with the sensor's TX on GPIO 4 and its RX on GPIO 5.

- `examples/presence-test.flow.json`, the test flow: at each change of state, the whole message in the console, and a
  colour on the pixel (GPIO 6): off for no one, red for moving, green for still, amber for both.
- `examples/gate-table.flow.json`: every 2 seconds, a table of each gate's energy beside its threshold, with a `*`
  where it's over. For choosing sensitivities.

## For flow authors and LLMs

For writing a flow file by hand or with an AI assistant. A flow file gives each node the `type` shown here, exactly
as written, and its properties by the names below. The file's own shape is in the user guide, [Writing flows with an
AI assistant](https://docs.thingstudio.net/ai-authoring/), "The flow file". Check a flow with `thingstudio-compile`
([Check a flow without the editor](https://docs.thingstudio.net/check-a-flow/)), passing this set's folder with
`--custom-nodes`.

<!-- flow-reference: generated by docs/make-flow-blocks.py from the descriptors in this folder. Don't edit by hand: change the descriptor and run it. -->

### ld2410c: `ld2410c/ld2410c`

Kind: source, event-driven. Inputs: none. Outputs: `msg` (bool).

| Property | Kind | Default | Allowed |
|---|---|---|---|
| `uartConfigId` | configRef | `""` | the `id` of a `thingstudio/config/uart` config in the flow |
| `send` | select | `"presence"` | one of `"presence"`, `"state"`, `"interval"`, `"all"` |
| `everyMs` | number | `1000` | 100 to 3600000; step 1 |
| `settings` | select | `"keep"` | one of `"keep"`, `"set"` |
| `movingGate` | number | `8` | 2 to 8; step 1 |
| `stillGate` | number | `8` | 2 to 8; step 1 |
| `holdS` | number | `5` | 0 to 65535; step 1 |
| `movingSensitivity` | text | `""` |  |
| `stillSensitivity` | text | `""` |  |
| `nodeId` | nodeId | `""` |  |

<!-- flow-reference: end -->

**Start from** `examples/presence-test.flow.json`, for `board:kitchen-sink-c3`: the sensor node, a **debug** node with
the full message, a function that turns `state` into a colour, and a UART config. Every example compiles clean in this
set's tests.

**Easy to get wrong:**

- `uartConfigId` is the `id` of a `thingstudio/config/uart` in the flow's `configs`, with `bus`, `tx`, `rx` and
  `"baudrate": 256000`. Left out, the baud rate is 9600: the compile warns, and the sensor doesn't answer.
- The config's `tx` is the **board's** transmit pin, which goes to the sensor's RX.
- No `uart_in` or `uart_out` on the same UART: the node does both, and the compile refuses them.
- `payload` is only presence, a bool. Distances and energies are other fields of the message, and a distance is `None`
  when there's no such target: check before doing arithmetic.
- `movingGate`, `stillGate`, `holdS` and the sensitivities do nothing unless `settings` is `"set"`.
- `movingSensitivity` is text with nine numbers, `stillSensitivity` text with seven (gates 2 to 8).
- `nodeId` is filled in by ThingStudio: leave it out of the flow file.

## Limits

- **Not yet run with a sensor.** Checked against the manual's own example frames and a simulated sensor.
- **`light` and `out`** come from two bytes the manual names but doesn't describe. The node reads them as ESPHome's
  LD2410 component does.
- **One person or several look alike.** The sensor gives one moving and one still target, a distance and no direction.
- **Set here:** the furthest gates, the hold time and the sensitivities. Not set: the gate size (75 or 20 cm), the baud
  rate, the light control of the OUT pin, Bluetooth, and the sensor's own background-noise calibration. Hi-Link's
  HLKRadarTool phone app does those.
- **Bluetooth is on, with a password everyone knows** (`HiLink`), as it comes from the factory. Someone nearby can
  change the sensor's settings. Change the password, or turn Bluetooth off, in Hi-Link's app.
- **Settings are given once, when the flow starts.** They can't be changed by a message.

## Licence

[Apache License 2.0](https://github.com/mkarliner/ThingStudioExtras/blob/main/LICENSE), copyright 2026 Mike Karliner,
carried in the add-on zip as `LICENSE`. No third-party code: the protocol is written from Hi-Link's manual.
