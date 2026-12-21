# VL53L0X nodes for ThingStudio

One node, **vl53l0x** (`vl53l0x/vl53l0x`): measures the distance to whatever is in front of a VL53L0X laser
time-of-flight sensor, from about 30 mm to 1.2 m (2 m with the long-range profile), and sends it in millimetres at a
fixed interval. Use it to see that something is there, how far away it is, or when it moves.

## What you need

- **The ThingStudio App, with these specs:** `node-descriptor` 2.0, `runtime-api` 1.0, `node-compile-context` 1.0, `library-format` 1.0, `flow-file` 1.0. The set depends on these, not on a ThingStudio release
  ([*Publishing add-ons*, "`requires`"](https://docs.thingstudio.net/publishing-add-ons/#requires)); it is tested with ThingStudio `main` @ d8b08089 (2026-12-18). `thingstudio-compile --spec-versions` prints the
  specs a ThingStudio build has ([*Check a flow without the editor*](https://docs.thingstudio.net/check-a-flow/), "Options"). ThingStudio Web has no custom nodes.
- **Any board with an I2C bus.** Tested with the compile checks on the kitchen-sink board (ESP32-C3) and the Pico.
- **A VL53L0X on a breakout board.** The VL53L0X itself is a chip about 4 mm long, too small to wire by hand, so it
  is sold soldered to a small board with pins, called a *breakout*. The common ones:

  | Breakout | How to tell | Pins |
  |---|---|---|
  | Adafruit VL53L0X (product 3317) | Adafruit's name and logo printed on it | VIN, GND, SCL, SDA, GPIO1, XSHUT |
  | Pololu VL53L0X carrier (item 2490) | "Pololu" printed on it | VDD, VIN, GND, SDA, SCL, XSHUT, GPIO1 |
  | Generic, "GY-530" or "GY-VL53L0XV2" | the GY- number printed on it | VIN, GND, SCL, SDA, GPIO1, XSHUT |

  The chip is the tiny black part with two round windows (the laser and the receiver), usually under a strip of
  yellow or clear film: peel the film off before you use it, or every reading is off. All three run from the board's
  3.3 V. This node works with any of them, and with any other VL53L0X breakout that brings out SCL and SDA. A VL53L1X
  or VL6180X looks the same but is a different chip, and this node refuses it (see below).

## Install

1. Copy this whole folder into `~/.thingstudio/custom-nodes/`.
2. In the editor, click **Reload custom nodes**. **vl53l0x** appears under **hardware**.

## Use

**Wire it.** Four wires; leave XSHUT and GPIO1 unconnected (the breakouts above pull XSHUT up on the board, which
keeps the sensor on):

| Breakout pin | Board |
|---|---|
| VIN | 3V3 (on the Pololu carrier, VIN, not VDD) |
| GND | GND |
| SCL | the I2C bus's SCL pin |
| SDA | the I2C bus's SDA pin |

The quickest start is `examples/distance-debug.flow.json`, for the kitchen-sink board with SCL on GPIO 5 and SDA on
GPIO 4. Open it, pick your board, check the pins in the I2C bus settings, and deploy: the console shows a distance
every half second.

To build your own, drop a **vl53l0x** node on the canvas, pick or add an I2C bus with **+** (see
[I2C bus](https://docs.thingstudio.net/nodes/i2c-bus/)), and wire its output on.

**Input:** none: it's a source.

**Output:** one message per interval, when the sensor sees something:

| Field | Value |
|---|---|
| `payload` | the distance in millimetres, a whole number |
| `topic` | `''` |

**Properties:**

| Property | Default | What it does |
|---|---|---|
| **I2C bus** | none | The bus the sensor is wired to. Required. The sensor is always at address 0x29. |
| **range profile** | default | How the sensor trades range, accuracy and time. **default**: 30 mm to 1.2 m, 33 ms per reading. **long range**: 30 mm to 2 m, 33 ms per reading, but only indoors without strong light, and noisier. **high accuracy**: 30 mm to 1.2 m, within about 3%, 200 ms per reading. **high speed**: 30 mm to 1.2 m, within about 5%, 20 ms per reading. |
| **interval (ms)** | 500 | How often to measure, 50 ms or more. |
| **offset (mm)** | 0 | Taken off every reading, to calibrate this sensor; a reading never goes below 0. See below. |

The figures are ST's, from the VL53L0X datasheet, for a white target. A dark target, a shiny or angled one, or bright
light shortens the range.

**Calibrate the offset once per sensor.** Each VL53L0X reads long or short by its own fixed amount, often tens of
millimetres, and the node doesn't correct for it by itself. Hold a flat, light-coloured card square to the sensor,
100 mm from its two windows, and read the console. Set **offset (mm)** to how much longer the reading is: 50 if it
shows 150. Check at 200 mm and 300 mm too: the error should be the same at each. If it grows with distance, an offset
won't fix it; see [Limits](#limits). A window or cover in front of the sensor changes the offset: calibrate with it in
place.

## Behaviour and failures

The sensor is set up at the first interval, not when the flow starts. Each interval is one measurement. When the
sensor sees nothing in range (a reading it marks as not valid, or its 8190 mm "nothing there"), the node sends
nothing for that interval: wire a **delay** or **filter** downstream if you need to know about the gaps.

The status dot shows **connected** once the sensor is set up. A failure sets the dot, prints one line to the console
(once, not at every interval), and sends nothing; the next interval sets the sensor up again from the start, so a
sensor that's plugged in or fixed later is picked up without a redeploy.

| Dot | Console | What happened, and what to do |
|---|---|---|
| disconnected | `vl53l0x: no reply at 0x29 on I2C bus <n> (<error>) -- check the wiring, the SCL and SDA pins and the sensor's power` | Nothing answers at 0x29. Check the four wires, that SCL and SDA aren't swapped, and the pins in the bus settings. [I2C device not answering](https://docs.thingstudio.net/debugging/#i2c-device-not-answering) shows how to scan the bus. |
| error | `vl53l0x: the chip at 0x29 on I2C bus <n> isn't a VL53L0X (model id 0x<id>, expected 0xEE) -- a VL53L1X or VL6180X needs a different node` | Something else answers at 0x29. Check the chip's name on the breakout or where you bought it. |
| error | `vl53l0x: the sensor on I2C bus <n> didn't finish its set-up (<step>: no answer within 500 ms) -- power-cycle the sensor; if it keeps failing, check its supply and wiring` | The sensor answered but stopped partway through setting up. Unplug the board's power (a reset isn't enough: the sensor keeps its state) and plug it in again. |
| error | `vl53l0x: no measurement from the sensor on I2C bus <n> (range: no answer within 500 ms) -- it will be set up again at the next interval; if this repeats, power-cycle the sensor` | A measurement didn't finish. The node starts over at the next interval. |

The compile refuses the node, naming it, when:

| Message | What to do |
|---|---|
| `vl53l0x has no I2C bus. Pick one, or add one with +.` | Pick the sensor's I2C bus. |
| `I2C bus <n> has no SCL pin set -- set it in the bus settings` (or `SDA`) | Set both pins in the I2C bus settings. |
| `node <id> is already a vl53l0x on I2C bus <n>: every VL53L0X answers at 0x29, so a bus takes one -- put the other sensor on a second I2C bus` | Two sensors on one bus would both answer at 0x29. Use a board with a second I2C bus for the second sensor. |
| `GPIO <n>: <node> sets it up as …, but <vl53l0x node> already has it as I2C bus <n> SCL. …` | The bus's pins are taken by the bus. Move the other node to a free pin. |

It warns `sends its readings nowhere: wire its output to something` when the output isn't wired.

Other I2C nodes, such as **bme280** or **display i2c**, can share the bus, each at its own address. Every node on
a bus must use the same bus settings.

## Example flows

- `examples/distance-debug.flow.json` (kitchen-sink board; SCL GPIO 5, SDA GPIO 4): a comment with the wiring, and
  **vl53l0x** wired to **debug**. With a hand 100 to 300 mm in front of the sensor, the console shows
  `DEBUG node=show payload=…` every half second with the distance in mm; with nothing in front, nothing.

## For flow authors and LLMs

For writing a flow file by hand or with an AI assistant. A flow file gives each node the `type` shown here, exactly
as written, and its properties by the names below. The file's own shape is in the user guide, [Writing flows with an
AI assistant](https://docs.thingstudio.net/ai-authoring/), "The flow file". Check a flow with `thingstudio-compile`
([Check a flow without the editor](https://docs.thingstudio.net/check-a-flow/)), passing this set's folder with
`--custom-nodes`.

<!-- flow-reference: generated by docs/make-flow-blocks.py from the descriptors in this folder. Don't edit by hand: change the descriptor and run it. -->

### vl53l0x: `vl53l0x/vl53l0x`

Kind: source. Inputs: none. Outputs: `msg` (number).

| Property | Kind | Default | Allowed |
|---|---|---|---|
| `i2cConfigId` | configRef | `""` | the `id` of a `thingstudio/config/i2c-bus` config in the flow |
| `profile` | select | `"default"` | one of `"default"`, `"long"`, `"accuracy"`, `"speed"` |
| `intervalMs` | number | `500` | 50 to 3600000; step 1 |
| `offsetMm` | number | `0` | -500 to 500; step 1 |
| `nodeId` | nodeId | `""` |  |

<!-- flow-reference: end -->

**Start from** `examples/distance-debug.flow.json`, for `board:kitchen-sink-c3`: the sensor node, a `debug` node,
and an I2C bus config. Every example compiles clean in this set's tests.

**Easy to get wrong:**

- `i2cConfigId` is the `id` of a `thingstudio/config/i2c-bus` in the flow's `configs`, with `bus`, `scl`, `sda` and
  `freq` set. Empty, or a bus without both pins, is refused.
- One vl53l0x per I2C bus: a second on the same bus config is refused. There's no address property: the sensor is
  always at 0x29.
- The payload is a number in mm, and some intervals send nothing (no target). Don't wire it to something that waits
  for a message every interval.
- `nodeId` is filled in by ThingStudio: leave it out of the flow file.

## Limits

- **One sensor per I2C bus.** Several on one bus need each sensor's XSHUT pin, to give each a new address at
  start-up; this node doesn't do that.
- **Polled only.** The sensor's GPIO1 interrupt pin isn't used.
- **Offset by hand.** The node doesn't read the per-chip offset ST stores in the sensor, or run ST's offset and
  cover-glass (crosstalk) calibrations: set **offset (mm)** instead. Crosstalk from a cover glass makes the error
  change with distance, which a fixed offset can't correct.
- **Settings are fixed per deploy.** Change the profile in the property panel and redeploy.
- **Tested on hardware only briefly:** a smoke test on the kitchen-sink board (ESP32-C3), which found the sensor
  reading about 50 mm long at 100, 200 and 300 mm, the reason for **offset (mm)**. The full hardware pass is still to do.

## Licences

`lib/vl53l0x.py` is ported from Pololu's [vl53l0x-arduino](https://github.com/pololu/vl53l0x-arduino) 1.3.1 (MIT),
which is itself based on ST's VL53L0X API (BSD 3-clause). Both licences are in `LICENSE-vl53l0x-arduino.txt` in this
folder. The rest of the set is ThingStudioExtras' own: [Apache License 2.0](https://github.com/mkarliner/ThingStudioExtras/blob/main/LICENSE), copyright 2026 Mike
Karliner. The add-on zip carries it as `LICENSE`.
