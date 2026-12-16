# VL53L0X

One node, `vl53l0x`, that reads the distance from a VL53L0X laser time-of-flight sensor on an I2C bus, in millimetres,
at a fixed interval. It's the worked example of a node built on a driver ported from another platform's library
(Pololu's Arduino library): made non-blocking, and checked against the original off the board.

**Status:** work in progress: compile- and simulator-tested, and run with a sensor on the kitchen-sink board
(ESP32-C3); the full hardware pass is still to do · **ThingStudio:** v0.17.3 (a09d3432, 2026-12-11) · **Nodes:** `vl53l0x`

| Doc | For |
|---|---|
| [`vl53l0x/README.md`](vl53l0x/README.md) | using the node: breakouts, wiring, install, properties, failures, limits |
| [`docs/how-it-works.md`](docs/how-it-works.md) | writing your own nodes, with this one as the example |
| `test/` | `setup.sh` builds the pins; `compile_test.py`, `vectors_test.py` and `node_test.py` say how to run them in their headers ([`AGENTS.md`](AGENTS.md), Commands) |

`docs/working-notes/` holds the set's briefings: history, not documentation.
