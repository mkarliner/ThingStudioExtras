# ESP32-CAM

One node, `camera snapshot`, that takes a JPEG picture with the AI Thinker ESP32-CAM's camera for each message, with
an example flow that serves a snapshot over HTTP. It's the worked example of a board-specific node that needs
firmware beyond stock MicroPython.

**Firmware required:** the board must run [micropython-camera-API](https://github.com/cnadler86/micropython-camera-API)
v0.6.2 (AI_THINKER image), not stock MicroPython or a ThingStudio image, which have no camera driver.

**Status:** tested on hardware (AI Thinker ESP32-CAM, 2026-12-06); needs third-party camera firmware · **ThingStudio:** `main` @ 69ab5bd3
(2026-12-06), not yet released · **Nodes:** `camera snapshot`

| Doc | For |
|---|---|
| [`esp32-cam/README.md`](esp32-cam/README.md) | using the node: camera firmware, install, properties, failures, example flow |
| [`docs/how-it-works.md`](docs/how-it-works.md) | writing your own nodes, with this one as the example |
| `test/` | `setup.sh` builds the pinned ThingStudio's `thingstudio-compile`; `compile_test.py` says how to run it in its header |

`docs/working-notes/` holds the set's briefing: history, not documentation.
