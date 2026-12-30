# LD2410C: rules for agents

Read the root `AGENTS.md` first: its rules hold here. This file adds only what is particular to this set.

## Status

Compile-tested and tested off the board; not yet run with a sensor. Pinned to ThingStudio v0.18.0 @ ccd913bd
(2026-12-21), the test build. Open for work: the hardware pass is next. Latest briefing:
`docs/working-notes/briefing-2026-12-24.md`.

## Commands

From the repository root, with `$WORK` a work folder outside the repository:

```
bash ld2410c/test/setup.sh $WORK
THINGSTUDIO_COMPILE=$WORK/ThingStudio/editor/dist-cli/thingstudio-compile.mjs python3 -B ld2410c/test/compile_test.py
python3 -B ld2410c/test/vectors_test.py
python3 -B ld2410c/test/node_test.py
MICROPYPATH=ld2410c/ld2410c/lib:$WORK/micropython/extmod $WORK/micropython/ports/unix/build-standard/micropython ld2410c/test/vectors_test.py
MICROPYPATH=ld2410c/ld2410c/lib:ld2410c/test:$WORK/micropython/extmod $WORK/micropython/ports/unix/build-standard/micropython ld2410c/test/node_test.py
```

`setup.sh` clones ThingStudio and MicroPython into `$WORK` and checks each is at its pin. On an empty `$WORK` a fresh
clone is at the default branch, so it stops and prints the `git checkout` to run: run that, then `setup.sh` again. A
first run takes a few minutes. `vectors_test.py` and `node_test.py` must pass under both interpreters.

## Interface spec

`docs/SPEC.md`, with `docs/vectors/frames.json`: the sensor's protocol as far as the node uses it. `vectors_test.py`
runs the vectors. Changes to the spec need Mike's permission (root `AGENTS.md`, "Interface specs in this repo").

## Tools

None.

## Secrets

None.

## Hardware

- **Board:** the kitchen-sink board (LuatOS ESP32C3-CORE), `board:kitchen-sink-c3`. The sensor is on GPIO 4 and 5, OUT
  not connected (Mike, 2026-12-24). The examples take that as the sensor's TX on GPIO 4 and its RX on GPIO 5; correct
  them if the hardware pass shows otherwise. GPIO 4 and 5 are also where the vl53l0x set has its I2C bus.
- **Sensor:** an HLK-LD2410C, board marked V1.1 (Mike's photo, 2026-12-24). Firmware not recorded yet.
- **Power:** 5 V, 200 mA. A power cycle clears engineering reports, not the settings.
- **Runbook:** in the latest briefing, "Next steps".

## Rules for this set

None.
