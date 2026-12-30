# LD2410C

One node, `ld2410c`, that reports whether someone is there from an HLK-LD2410C 24 GHz radar on a UART: moving or
still, how far away, and the energy in each of the sensor's nine range gates. It can also set the sensor's range, hold
time and sensitivities. It's the worked example of a node that speaks a two-way binary protocol over a UART.

**Status:** work in progress: compile- and simulator-tested; not yet run with a sensor · **Needs:** `node-descriptor` 2.1, `runtime-api` 1.0, `node-compile-context` 1.0, `library-format` 1.0, `flow-file` 1.0; tested with ThingStudio v0.18.0 @ ccd913bd (2026-12-21) · **Nodes:** `ld2410c`

| Doc | For |
|---|---|
| [`ld2410c/README.md`](ld2410c/README.md) | using the node: wiring, install, messages, settings, failures, limits |
| [`docs/how-it-works.md`](docs/how-it-works.md) | writing your own nodes, with this one as the example |
| [`docs/SPEC.md`](docs/SPEC.md) | the sensor's serial protocol, as far as the node uses it, and its `vectors/` |
| `test/` | `setup.sh` builds the pins; `compile_test.py`, `vectors_test.py` and `node_test.py` say how to run them in their headers ([`AGENTS.md`](AGENTS.md), Commands) |

`docs/working-notes/` holds the set's briefings: history, not documentation.
