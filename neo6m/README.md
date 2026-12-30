# NEO-6M GPS

One node, `gps fix`, that turns the text a u-blox NEO-6M GPS receiver sends into positions: latitude and longitude,
with altitude, speed, course and UTC time. The built-in **uart in** node does the serial work. It's the worked example
of a small node that builds on a built-in one instead of driving the hardware itself.

**Status:** work in progress: compile-tested and tested off the board; not yet run with a GPS · **Needs:** `flow-file` 1.0, `library-format` 1.0, `node-descriptor` 2.1, `runtime-api` 1.0, and the built-in **uart in** node (since v0.18.0); tested with ThingStudio v0.18.0 (`ccd913bd`, 2026-12-21) · **Nodes:** `gps fix`

| Doc | For |
|---|---|
| [`neo6m/README.md`](neo6m/README.md) | using the node: wiring, install, outputs, failures, limits |
| [`docs/how-it-works.md`](docs/how-it-works.md) | writing your own nodes, with this one as the example |
| `test/` | `setup.sh` builds the pins; `compile_test.py`, `vectors_test.py` and `node_test.py` say how to run them in their headers ([`AGENTS.md`](AGENTS.md), Commands) |

`docs/working-notes/` holds the set's briefings: history, not documentation.
