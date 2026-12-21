# ESP32-CAM nodes for ThingStudio

One node, **camera snapshot** (`esp32cam/snapshot`): each message that arrives takes a JPEG picture with the board's
camera and sends it on, so a flow can serve a picture to a browser, post it somewhere, or keep one on a schedule.

> **Firmware required.** The node only works on a board flashed with the
> [micropython-camera-API](https://github.com/cnadler86/micropython-camera-API) firmware, release v0.6.2, AI_THINKER
> image. Stock MicroPython and the ThingStudio custom images have no camera driver: on them, every snapshot fails with
> `camera snapshot: this firmware has no camera module`. [Install](#install) says how to flash it.

## What you need

- **A board with a camera that the node knows.** For now that's the AI Thinker ESP32-CAM (OV2640 camera, 4 MB PSRAM),
  picked by hand in the editor as **AI Thinker ESP32-CAM**. On any other board the compile refuses the node.
- **The ThingStudio App, with these specs:** `node-descriptor` 2.0, `runtime-api` 1.0, `node-compile-context` 1.0, `flow-file` 1.0. The set depends on these, not on a ThingStudio release
  ([*Publishing add-ons*, "`requires`"](https://docs.thingstudio.net/publishing-add-ons/#requires)); it is tested with ThingStudio `main` @ d8b08089 (2026-12-18). `thingstudio-compile --spec-versions` prints the
  specs a ThingStudio build has ([*Check a flow without the editor*](https://docs.thingstudio.net/check-a-flow/), "Options"). ThingStudio Web has no custom nodes.
  The board definition is built in, not a spec: **AI Thinker ESP32-CAM** is in the board list from v0.17.0. See
  [Install ThingStudio](https://docs.thingstudio.net/getting-started/#step-1-install-thingstudio).
- **Firmware with a camera driver.** Stock MicroPython has no camera module, and neither does the ThingStudio custom
  image, so the board's default build (which **Install firmware…** preselects for this board) can't take pictures.
  The node is written for the [micropython-camera-API](https://github.com/cnadler86/micropython-camera-API) driver
  by Christopher Nadler (MIT licence), release **v0.6.2**. That's MicroPython with the camera driver added; it is
  third-party firmware, not part of ThingStudio or MicroPython.

## Install

### The firmware, once

1. On the driver's [v0.6.2 release](https://github.com/cnadler86/micropython-camera-API/releases/tag/v0.6.2),
   download the image for the AI Thinker board (its name ends in `AI_THINKER`) and unzip it: you want
   `firmware.bin`. Note its SHA-256 (`shasum -a 256 firmware.bin`) so you can tell later which image a board has.
2. Put the ESP32-CAM in download mode: on the ESP32-CAM-MB base, hold **IO0**, tap **RST**, release **IO0**. With a
   serial adapter, wire GPIO 0 to GND and reset.
3. In the editor, choose **Tools → Install firmware…**, pick the serial port, set **Chip family** to ESP32, and pick
   `firmware.bin` under **Or use your own image file**. Leave **Address** at the ESP32's `0x1000`. See
   [Install MicroPython](https://docs.thingstudio.net/installing-micropython/).
4. Reset the board (remove the GPIO 0 wire first), [connect](https://docs.thingstudio.net/connecting/), and choose
   **Tools → Install runtime…**.

Flashing erases the board, so its flow and settings go too.

### The node

1. Copy this whole folder into `~/.thingstudio/custom-nodes/`.
2. In the editor, click **Reload custom nodes**. **camera snapshot** appears under **hardware**.

## Use

The quickest start is `examples/snapshot-http.flow.json`, on a board with the camera firmware. Its canvas carries a
comment repeating the firmware requirement. Open it, set its WiFi credential (the **WiFi** field on
the **http in** node), pick the **AI Thinker ESP32-CAM** board, and deploy. Then open
`http://<board address>/snapshot` in a browser, or:

```
curl -o snap.jpg http://<board address>/snapshot
```

To build your own, wire anything into the node's input: each message is one picture.

**Input:** any message. Its payload is ignored and replaced; every other field, including `topic` and the hidden
link an **http in** message carries, goes through unchanged, so **http in → camera snapshot → http response** works.

**Output:** the same message, with:

| Field | Value |
|---|---|
| `payload` | the picture, as JPEG `bytes` |
| `width`, `height` | the picture's size in pixels |

**Properties:**

| Property | Default | What it does |
|---|---|---|
| **frame size** | VGA (640x480) | The picture size, from QQVGA (160x120) to UXGA (1600x1200), the OV2640's largest. Bigger takes longer to capture and to send. |
| **JPEG quality (%)** | 80 | 1 to 85. Higher is better and bigger. Above 85 the pictures get so big that the camera starts dropping frames. |
| **flip vertically** | off | Turn the picture upside down. With **mirror horizontally** too, it's rotated 180 degrees. |
| **mirror horizontally** | off | Swap left and right. |
| **flash LED** | off | Light the white flash LED (GPIO 4) for each picture. |
| **capture timeout (ms)** | 5000 | 100 to 60000. How long to wait for a picture before the node fails. |

## Behaviour and failures

The camera starts with the first message, not when the flow starts, so a board whose camera won't start still runs
the rest of its flow, and the failure is reported against this node. Once started, the camera stays on until the
flow is redeployed or stopped.

Each message takes a new picture: the node throws away any frame the camera took earlier and waits for the next.
With **flash LED** on, it lights the LED, throws away the first frame (it began before the LED came on), keeps the
second, and turns the LED off. Messages that arrive while a picture is being taken wait their turn.

The compile refuses the node, naming it, when:

| Message | What to do |
|---|---|
| `needs a board with a camera (AI Thinker ESP32-CAM), but no board is chosen -- …` (or `but the flow is for <board>`) | Pick the AI Thinker ESP32-CAM board for the flow. |
| `the board has one camera, and node <id> is already a camera snapshot -- …` | Keep one camera snapshot node and wire every trigger into it. |
| `GPIO <n>: <node> sets it up as …, but <this node> already has it as camera …` | The camera owns GPIO 0, 5, 18, 19, 21, 22, 23, 25, 26, 27, 32, 34, 35, 36 and 39; with **flash LED** on, GPIO 4 too. Move the other node to a free pin. |

It warns `sends its snapshots nowhere: wire its output to something` when the output isn't wired.

On the board, a failure stops that message and goes to the console against the node. In the example flow, the browser
gets a 500 once the **http in** response timeout runs out.

| Message | What happened, and what to do |
|---|---|
| `camera snapshot: this firmware has no camera module -- …` | The board runs firmware without the camera driver, such as stock MicroPython. Flash the camera image (Install, above). |
| `camera snapshot: the camera didn't start (<reason>) -- …` | The driver couldn't talk to the camera. Check the ribbon cable is pushed fully home and latched, that the image is the PSRAM camera image, and that the board is powered from 5 V. If it worked before a redeploy, reset the board. The node tries again with the next message. |
| `camera snapshot: no picture from the camera within <n> ms -- …` | No frame came in time. Try a smaller frame size or a longer capture timeout. If every message fails like this, reset the board. |
| `camera snapshot: the camera said a picture was ready but gave none -- …` | The driver lost the frame, usually because it didn't fit its buffer. Lower the JPEG quality or the frame size. |

The board resetting as soon as WiFi starts is a brown-out, not the node: see
[My ESP32-CAM resets as soon as WiFi starts](https://docs.thingstudio.net/faq/#my-esp32-cam-resets-as-soon-as-wifi-starts-why).

## Example flows

- `examples/snapshot-http.flow.json` (AI Thinker ESP32-CAM, with the camera firmware): a **comment** stating the
  firmware requirement, and an **http in** node on port 80, path `/snapshot`,
  wired through **camera snapshot** to **http response**. Each GET of `/snapshot` returns a new 640x480 JPEG.

## For flow authors and LLMs

For writing a flow file by hand or with an AI assistant. A flow file gives each node the `type` shown here, exactly
as written, and its properties by the names below. The file's own shape is in the user guide, [Writing flows with an
AI assistant](https://docs.thingstudio.net/ai-authoring/), "The flow file". Check a flow with `thingstudio-compile`
([Check a flow without the editor](https://docs.thingstudio.net/check-a-flow/)), passing this set's folder with
`--custom-nodes`.

<!-- flow-reference: generated by docs/make-flow-blocks.py from the descriptors in this folder. Don't edit by hand: change the descriptor and run it. -->

### camera snapshot: `esp32cam/snapshot`

Kind: transform. Inputs: `msg` (any). Outputs: `msg` (bytes).

| Property | Kind | Default | Allowed |
|---|---|---|---|
| `frameSize` | select | `"VGA"` | one of `"QQVGA"`, `"QVGA"`, `"CIF"`, `"VGA"`, `"SVGA"`, `"XGA"`, `"HD"`, `"SXGA"`, `"UXGA"` |
| `quality` | number | `80` | 1 to 85; step 1 |
| `vflip` | boolean | `false` |  |
| `hmirror` | boolean | `false` |  |
| `flash` | boolean | `false` |  |
| `timeoutMs` | number | `5000` | 100 to 60000; step 100 |

<!-- flow-reference: end -->

**Start from** `examples/snapshot-http.flow.json`, for the AI Thinker ESP32-CAM: an `http in` node, the camera
node, and an `http response` node. Every example compiles clean in this set's tests.

**Easy to get wrong:**

- Compile for `board:ai-thinker-esp32-cam`. Any other board, or none, is refused.
- One camera node per flow: the board has one camera.
- The camera's pins are taken, and so is GPIO 4 when `flash` is on: another node on those pins is refused.
- The output is bytes (the JPEG): wire it to something that takes bytes, such as an `http response`. Keep `timeoutMs`
  shorter than the `http in` node's response timeout.
- The compile can't tell whether the board has the camera firmware: without it, the node fails on the board.

## Limits

- **No `Content-Type`.** **http response** sends no `Content-Type` header
  ([http response](https://docs.thingstudio.net/nodes/http-response/)), so the reply isn't labelled as a JPEG.
  Browsers and `curl -o` handle it; a client that insists on the header won't.
- **One picture at a time, JPEG only.** No video stream, and no raw pixel formats.
- **One board.** Other camera boards need their pins added to the node; see the set's `docs/how-it-works.md` in the
  [ThingStudioExtras repository](https://github.com/mkarliner/ThingStudioExtras).
- **Settings are fixed per deploy.** Frame size, quality, flip and mirror are set when the camera starts. Change them
  in the property panel and redeploy.
- **GPIO 4 is shared.** The flash LED is wired to the SD card's D1 line, so it flickers with SD traffic, and the
  node can't light it if the SD card is in 4-bit use.
- **Tested on a board:** an AI Thinker ESP32-CAM, on 2026-12-06: the example flow at frame sizes up to UXGA
  (1600x1200), including UXGA at quality 85; the flash LED; and repeated redeploys. The capture-timeout and
  start-failure messages haven't been seen on a board.
- **The board itself is temperamental.** It draws close to what a USB port can supply, and often needs a power cycle
  (unplug and replug, not just **RST**) before it starts cleanly. A 5 V supply that can give at least 500 mA helps.
  That's the board, not the node: see the FAQ entry above.

## Licence

[Apache License 2.0](https://github.com/mkarliner/ThingStudioExtras/blob/main/LICENSE), copyright 2026 Mike Karliner. The add-on zip carries it as `LICENSE`.
