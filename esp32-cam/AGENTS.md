# ESP32-CAM: rules for agents

Read the root `AGENTS.md` first: its rules hold here. This file adds only what is particular to this set.

## Status

Tested on an AI Thinker ESP32-CAM (2026-12-06). Pinned to ThingStudio `main` @ d8b08089 (2026-12-18); the board needs v0.17.0 or later, the first release
with its definition. Latest briefing: `docs/working-notes/briefing.md`.

## Commands

From the repository root, with `$WORK` a work folder outside the repository:

```
bash esp32-cam/test/setup.sh $WORK
THINGSTUDIO_COMPILE=$WORK/ThingStudio/editor/dist-cli/thingstudio-compile.mjs python3 -B esp32-cam/test/compile_test.py
```

On an empty `$WORK`, `setup.sh` clones ThingStudio, finds it isn't at the pin and prints the `git checkout` to run:
run that, then `setup.sh` again. It builds only `thingstudio-compile` (`npm ci --ignore-scripts`,
`npm run build:cli`). `compile_test.py` is the set's only test (18 cases on 2026-12-11): the node has no library, so
there are no vectors and no MicroPython build.

## Interface spec

None: the node's contract is its descriptor and the bundle README.

## Tools

None.

## Secrets

None.

## Hardware

- **Board:** AI Thinker ESP32-CAM, `board:ai-thinker-esp32-cam`. The compile hook refuses any other board, and a
  second snapshot node in a flow.
- **Firmware:** micropython-camera-API v0.6.2, AI_THINKER image (Mike, 2026-12-06). Stock MicroPython and the
  ThingStudio images have no camera module. This is an exception to "board code uses MicroPython and what the user
  guide documents"; `docs/core-requests/2026-12-06-camera-firmware.md` asks core for a supported image. The image's
  SHA-256 isn't recorded yet: record it in `THIRD-PARTY.md` at the first download.
- **Power:** the board needs frequent power cycles and runs near the limit of USB power (Mike, 2026-12-06). Expect
  both in a board pass.

## Rules for this set

- Don't pull the camera's ribbon cable to see the start-failure message: the cables on these boards are too fragile
  (Mike, 2026-12-06).
