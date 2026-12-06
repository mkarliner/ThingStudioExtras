# How esp32-cam works

For someone writing their own custom nodes. This set is one node, `camera snapshot`, and it's the example of a
**board-specific** node: one that only makes sense on a board with particular hardware wired to particular pins, and
that needs firmware beyond stock MicroPython. Read it beside the user guide's
[Writing custom nodes](https://docs.thingstudio.net/custom-nodes/) page: each part below names the section it follows.

## What it does

`camera snapshot` is a transform. Each message that comes in takes a JPEG picture with the board's camera, and goes out
with the picture in `payload` and its size in `width` and `height`. The user's view (firmware, install, properties,
every failure) is the bundle's [README](../esp32-cam/README.md).

## The files

The bundle, `esp32-cam/esp32-cam/`, is what a user copies into `~/.thingstudio/custom-nodes/` (*Bundles*).

| File | Job | User guide |
|---|---|---|
| `camera_snapshot.node.json` | the descriptor: palette entry, ports, properties | *The descriptor: `<name>.node.json`* |
| `camera_snapshot.compile.py` | runs in the editor: checks the board, supplies its camera pins, claims them | *Compile time: `<name>.compile.py`* |
| `camera_snapshot.node.py` | runs on the board: starts the camera on the first message, takes a picture per message | *The behavior: `<name>.node.py`*, *Pins and buses*, *Cleanup* |
| `examples/snapshot-http.flow.json` | `http in` → `camera snapshot` → `http response`, with a `comment` on the canvas stating the firmware requirement | [http in](https://docs.thingstudio.net/nodes/http-in/), [http response](https://docs.thingstudio.net/nodes/http-response/) |
| `README.md` | the user docs | |

Development only: `THINGSTUDIO_VERSION` (the build the set is checked against, by full commit), `test/setup.sh`
(builds that ThingStudio's `thingstudio-compile` in a work folder) and `test/compile_test.py`.

The board side uses one module outside MicroPython and the user guide: `camera`, from the
[micropython-camera-API](https://github.com/cnadler86/micropython-camera-API) firmware (v0.6.2, MIT). ThingStudio
doesn't send it; it's in the firmware. It is recorded in the repository's `THIRD-PARTY.md`.

## Walkthrough

### The descriptor

```json
"type": "esp32cam/snapshot",
"kind": "transform",
"ports": {
  "inputs":  [ { "name": "msg", "type": "any" } ],
  "outputs": [ { "name": "msg", "type": "bytes" } ]
},
```

A `transform` takes one message and returns it, so the hidden link that an `http in` message carries to its client
survives, and `http response` can answer it ([http in](https://docs.thingstudio.net/nodes/http-in/), "Wiring": a node
that returns a new message drops the link). The output is declared `bytes` because that's what goes in `payload`
(*Node conventions*, "Ports"), so a wire into a node that wants a `bool` or a `number` is refused at compile time.

The properties are the picture settings that stay fixed for a deploy: a `select` for the frame size (its values are
the driver's `FrameSize` names), numbers with `min`/`max` for quality and the timeout, and booleans for flip, mirror
and flash. Every one has a `help` line. There's no pin property: the user doesn't choose the camera's pins, the board
does. There's no `requires` either: board capabilities (`wifi`, `ble`, …) have no word for a camera, so the compile
hook does that check.

### The compile hook

The hook is where a board-specific node gets its board. It keeps the pins in a table keyed by board id:

```python
BOARDS = {
    'ai-thinker-esp32-cam': {
        'data': [5, 18, 19, 21, 36, 39, 34, 35],    # CAM_D0 .. CAM_D7
        'pclk': 22, 'vsync': 25, 'href': 23, 'sda': 26, 'scl': 27, 'xclk': 0,
        'xclkFreq': 20000000, 'powerdown': 32, 'reset': -1, 'flashLed': 4,
    },
}
```

The numbers are the `CAM_*` and `FLASH_LED` pins that the board definition labels:
`thingstudio-compile --board-info board:ai-thinker-esp32-cam` prints them (*Check a flow without the editor*). Then:

1. **The board.** `ctx["target"]["boardId"]` names the board the flow is compiled for, or `ctx["target"]` is `None`
   when there's none. Any board not in the table is a compile error naming the boards that are.
2. **One camera.** `ctx["nodesOfType"]` lists every node of this type in the flow. More than one is an error: two
   nodes starting the same camera would fight over it.
3. **Pins to the board.** `{'properties': {'cam': ...}}` merges the pin table into what `camera_snapshot.node.py`
   gets as `properties['cam']`. The Python holds no pin numbers, so another board is one more entry in `BOARDS`.
4. **Claims.** Every camera pin is returned as `{"resource": "GPIO 22", "use": "camera"}`, and GPIO 4 as well when
   **flash LED** is on. The compiler checks claims as it checks `pin` fields, so a `gpio out` on GPIO 0 (the camera
   clock) is a compile error naming both nodes, not a board that hangs.
5. **A warning** when the output isn't wired, from `ctx["node"]["wired"]`.

### The node's Python

Setup runs once per deploy. It imports the driver without failing on a board that lacks it, gets the flash LED pin
through `runtime.shared` so it's built the way a `gpio out` would build it (*Pins and buses*), and registers a
cleanup that turns the camera off on redeploy (*Cleanup*): the driver holds the camera until `deinit()`, and a second
start without it fails.

```python
try:
    import camera as _camera
except ImportError:
    _camera = None
```

`run` takes one picture per message, as named steps, each with one failure that says what to do:

| Step | When | Failure |
|---|---|---|
| import | setup | `this firmware has no camera module -- …`, raised by the start step |
| start | first message (and each one after a failed start) | `the camera didn't start (<reason>) -- …` |
| grab | every message | `no picture from the camera within <n> ms -- …`, or `… gave none -- …` |
| send | every message | none: the frame is copied into `msg['payload']` |

The camera starts on the first message rather than in setup. An error in `run` is reported against the node
(*Node conventions*, "Errors"), and the rest of the flow (the web server, say) keeps going. The user guide doesn't say
what an error in setup does; the generated code (`thingstudio-compile --out`) runs setup as the flow file loads,
outside the per-node error handling, so a camera that won't start there would take the whole flow down unattributed.
That gap is in the core request on board pins (`docs/core-requests/2026-12-06-board-hardware-for-hooks.md`).

The driver is set to JPEG with one frame buffer in `WHEN_EMPTY` mode. In that mode the buffer holds the frame the
camera took after the last one was handed back, which may be minutes old, so `_grab` hands it back with
`free_buffer()` and waits for the next, polling `frame_available()` every 10 ms with an `await` so the rest of the
flow runs meanwhile. The deadline is the **capture timeout**. With the flash, the first new frame is thrown away
because its exposure began before the LED was on.

`capture()` returns a `memoryview` into the driver's buffer. The node copies it with `bytes(...)` and hands the buffer
back, so the message owns its picture and the camera is free for the next. An `asyncio.Lock` serialises snapshots,
so two messages at once can't free each other's frame.

## Design decisions

- **Pins in the hook, not properties.** The camera's wiring isn't a choice the user makes. Pin properties would invite
  wrong values and couldn't be checked against the hardware; the table can be checked against `--board-info`.
- **Refuse other boards.** A camera node on a board without a camera can only fail on the board. Failing at compile
  time names the problem before deploy.
- **One node per flow.** The alternative, several nodes sharing one camera, needs shared settings (whose frame size
  wins?). One node, with every trigger wired into it, has no such question.
- **Start lazily, retry by message.** Every message runs the same steps from the same state; a failed start leaves no
  camera, so the next message starts it again. Nothing retries on its own.
- **JPEG only.** Raw formats at useful sizes don't fit an ESP32's memory comfortably and nothing downstream in
  ThingStudio reads them.
- **Third-party firmware.** The user guide documents no camera support, so the node depends on firmware outside
  ThingStudio. That's recorded in `THIRD-PARTY.md`, the bundle README says which image, and a core request asks for a
  camera-capable image (`docs/core-requests/2026-12-06-camera-firmware.md`).

## Testing

`test/compile_test.py` runs `thingstudio-compile` (the build in `THINGSTUDIO_VERSION`, made by `test/setup.sh`)
over 18 cases: the example shape, every frame size, another board, no board, two snapshot nodes, a pin clash on the
camera clock, GPIO 4 free without flash and claimed with it, the unwired-output warning, and the shipped example
with `--layout --strict`. The compile also syntax-checks the generated MicroPython with `mpy-cross`.

On a board (2026-12-06): the example flow on an AI Thinker ESP32-CAM with the v0.6.2 AI_THINKER image returned a
picture per request at frame sizes up to UXGA, including UXGA at quality 85, the top of the range. The flash LED
worked, and repeated redeploys restarted the camera each time, so the cleanup releases it. Not seen on a board: the
capture-timeout message.
The start-failure message is checked by reading only: the camera's ribbon cable is too fragile to pull for a test.

## Making your own from this

For another board-specific node (a different camera board, or any hardware fixed to a board's pins):

- Copy the hook's shape: a table keyed by `ctx["target"]["boardId"]`, an error for boards not in it, the table
  handed over as a property, and claims for every pin the hardware uses.
- Take the pins from `--board-info`, never from a datasheet you remember.
- For another camera board, add an entry to `BOARDS`: the driver's `Camera()` takes the same pin names on every board.
- Start hardware in `run` when a failure to start shouldn't take the whole flow down, and register a cleanup for
  anything that must be released before a redeploy can start it again.
