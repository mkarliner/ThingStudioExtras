# VL53L0X: rules for agents

Read the root `AGENTS.md` first: its rules hold here. This file adds only what is particular to this set.

## Status

Compile-tested, tested off the board, and run with a sensor on the kitchen-sink board (Mike). Pinned to ThingStudio `main` @
d8b08089 (2026-12-18). Open for work: the full hardware pass is next. Latest briefing: `docs/working-notes/briefing-2026-12-13.md`.

## Commands

From the repository root, with `$WORK` a work folder outside the repository:

```
bash vl53l0x/test/setup.sh $WORK
THINGSTUDIO_COMPILE=$WORK/ThingStudio/editor/dist-cli/thingstudio-compile.mjs python3 -B vl53l0x/test/compile_test.py
python3 -B vl53l0x/test/vectors_test.py
python3 -B vl53l0x/test/node_test.py
MICROPYPATH=vl53l0x/vl53l0x/lib:vl53l0x/test:$WORK/micropython/extmod $WORK/micropython/ports/unix/build-standard/micropython vl53l0x/test/vectors_test.py
MICROPYPATH=vl53l0x/vl53l0x/lib:vl53l0x/test:$WORK/micropython/extmod $WORK/micropython/ports/unix/build-standard/micropython vl53l0x/test/node_test.py
```

`setup.sh` clones three repositories into `$WORK` and checks each is at its pin: ThingStudio (builds
`thingstudio-compile` with `npm ci --ignore-scripts`), MicroPython (builds the unix port and `mpy-cross`) and Pololu's
vl53l0x-arduino (not built; source for the reference). On an empty `$WORK` a fresh clone is at the default branch, so
it stops and prints the `git checkout` to run: run that, then `setup.sh` again. A first run takes a few minutes.

`vectors_test.py` and `node_test.py` run under Python 3 and the MicroPython unix port, and both must pass under both.
`vectors_test.py` reads `test/vectors/reference.json`. Remake that only when `tools/reference/` or
`test/sensor_model.py` changes, with `bash vl53l0x/tools/make-reference.sh $WORK` (needs a C++ compiler), and commit
it with the change.

## Interface spec

None. The node's contract is its descriptor and the bundle README. The driver's contract is Pololu's library at the
pin in `test/POLOLU_VERSION`: `vectors_test.py` checks the port against it.

## Tools

- `tools/make-reference.sh`, with `tools/reference/`: compiles Pololu's library at the pin against a simulated sensor
  (`reference.cpp`, with stub `Arduino.h` and `Wire.h`) and writes `test/vectors/reference.json`. Needs `g++` or
  `c++` and the Pololu checkout `setup.sh` makes. Builds its binary in `$WORK`; writes only that JSON in the repo.
  `test/sensor_model.py` is the same simulated sensor in Python: change the two together.

## Secrets

None.

## Hardware

- **Board for the hardware pass:** the kitchen-sink board (LuatOS ESP32C3-CORE), `board:kitchen-sink-c3`, with the
  sensor on I2C bus 0, SCL GPIO 5, SDA GPIO 4 (Mike, 2026-12-13). GPIO 0, 3 and 6 are the board's potentiometer,
  button and pixel; 2, 8, 9 are strapping pins; 18 and 19 are USB.
- **Sensor:** a VL53L0X breakout; which one isn't recorded yet.
- **Firmware:** stock MicroPython or the ThingStudio image: the node needs nothing else.
- **Power-cycle, don't just reset,** to clear the sensor: it keeps its settings through a board reset. That's also
  what `node_test.py` and `vectors_test.py`'s "then" cases check the driver copes with.
- **Runbook:** in the latest briefing, "Next steps".

## Rules for this set

- The driver writes what Pololu's library at the pin writes, register for register; `vectors_test.py` checks it.
  Change a register sequence only by moving the pin to a newer Pololu release and remaking the reference (Mike chose
  porting Pololu's library, 2026-12-13).
