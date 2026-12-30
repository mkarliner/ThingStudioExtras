# NEO-6M GPS: rules for agents

Read the root `AGENTS.md` first: its rules hold here. This file adds only what is particular to this set.

## Status

Compile-tested and tested off the board; the hardware pass is still to do. Pinned to ThingStudio v0.18.0 (ccd913bd) and
MicroPython v1.29.0 (0fd6c573). Open for work. Latest briefing: `docs/working-notes/briefing-2026-12-22.md`.

## Commands

From the repository root, with `$WORK` a work folder outside the repository:

```
bash neo6m/test/setup.sh $WORK
THINGSTUDIO_COMPILE=$WORK/ThingStudio/editor/dist-cli/thingstudio-compile.mjs python3 -B neo6m/test/compile_test.py
python3 -B neo6m/test/vectors_test.py
python3 -B neo6m/test/node_test.py
MICROPYPATH=neo6m/neo6m/lib:$WORK/micropython/extmod $WORK/micropython/ports/unix/build-single/micropython neo6m/test/vectors_test.py
MICROPYPATH=neo6m/neo6m/lib:$WORK/micropython/extmod $WORK/micropython/ports/unix/build-single/micropython neo6m/test/node_test.py
```

`setup.sh` clones ThingStudio and MicroPython into `$WORK` and checks each is at its pin. On an empty `$WORK` a fresh
clone is at the default branch, so it stops and prints the `git checkout` to run: run that, then `setup.sh` again.

`vectors_test.py` and `node_test.py` must pass under Python 3 and both MicroPython builds: `build-standard`, and
`build-single`, whose 32-bit floats are what an ESP32 or RP2040 has. `build-single` is the one that counts.

## Interface spec

None. The receiver's side is u-blox's *u-blox 6 Receiver Description Including Protocol Specification*
(GPS.G6-SW-12013), the NMEA chapters; `test/vectors/lines.json` holds its two example sentences and our own cases. The
node's side is its descriptor and the bundle README.

## Tools

None.

## Secrets

None. A real receiver's output holds its position: don't commit a capture from Mike's.

## Hardware

- **Board for the hardware pass:** the kitchen-sink board (LuatOS ESP32C3-CORE), `board:kitchen-sink-c3`, GPS TX to
  GPIO 7 and GPS RX to GPIO 10, on UART 1. Chosen as free of the board's own wiring and of the VL53L0X (GPIO 4, 5).
- **Receiver:** a NEO-6M breakout; which one isn't recorded yet.
- **Runbook:** in the latest briefing, "Next steps".

## Rules for this set

- The node doesn't open the UART: the built-in **uart in** does. Don't add a driver.
- Never raise for what the receiver sends: a node error stops the chain until the next deploy.
