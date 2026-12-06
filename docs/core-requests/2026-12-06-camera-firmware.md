# Firmware with a camera driver for the ESP32-CAM board

**Type: core.** Not filed yet.

## What we were trying to do

Write `camera snapshot` (`esp32-cam` set): a custom node that takes a JPEG with the AI Thinker ESP32-CAM's camera,
and a test flow that serves it through `http in` / `http response`.

## What the user guide says

- *Boards and processors*, "Built-in boards" (`boards.md`, main @ 69ab5bd3): the ESP32-CAM row ends "Camera pins are
  labelled; there is no camera node yet." `--board-info board:ai-thinker-esp32-cam` adds: "The camera needs firmware
  with a camera driver and has no ThingStudio node yet."
- *Custom firmware*: the ThingStudio images are for a classic ESP32 without PSRAM, the C3 and the C5. None has a
  camera driver, and none suits a board with PSRAM.
- The board definition's `variant` is `esp32-spiram`, so **Install firmware…** preselects stock MicroPython's SPIRAM
  build, which has no `camera` module either.

## What happened

With no firmware from ThingStudio that can drive the camera, the node is written for third-party firmware:
[micropython-camera-API](https://github.com/cnadler86/micropython-camera-API) v0.6.2 (MIT), flashed by the user
through **Or use your own image file**. That breaks two Extras rules: board code using only MicroPython and what the
user guide documents, and third-party code pinned by hash (the release image isn't built reproducibly: its CI takes
MicroPython's latest release at build time, and Extras couldn't download it to record a hash).

## What we need

A camera-capable firmware for the ESP32-CAM that ThingStudio lists and checks, as it does its own images: either a
ThingStudio image for classic ESP32 with PSRAM that includes a camera driver, or a pinned third-party camera build in
the **Install firmware…** catalog for this board, with its SHA-256. And the user guide saying which `camera` API it
provides, so a custom node can be written against the guide.
