# ThingStudioExtras

Optional custom nodes for [ThingStudio](https://thingstudio.net), the flow-based editor for MicroPython boards.
Nothing here ships with ThingStudio. Each set below is a self-contained folder: to use one, copy its bundle folder
into `~/.thingstudio/custom-nodes/` and click **Reload custom nodes** in the editor. The set's own README says what
it needs.

## Sets

| Set | Nodes | Status | Needs |
|---|---|---|---|
| [Home Assistant](home-assistant/) | `ha device`, `ha sensor`, `ha binary sensor`, `ha switch`, `ha number`, `ha select`, `ha button` | frozen: built into ThingStudio since v0.16.0, so [use the built-in nodes](https://docs.thingstudio.net/home-assistant/) | ThingStudio App v0.14.0 up to, not including, v0.16.0 |
| [Wake on LAN](wake-on-lan/) | `wol` | work in progress | `node-descriptor` 2.0, `runtime-api` 1.0 and more: see the set |
| [ESP32-CAM](esp32-cam/) | `camera snapshot` | tested on hardware; needs third-party camera firmware | `node-descriptor` 2.0, `runtime-api` 1.0 and more: see the set; the built-in ESP32-CAM board (v0.17.0 or later) |
| [VL53L0X](vl53l0x/) | `vl53l0x` | work in progress: run on the kitchen-sink board, full hardware pass still to do | `node-descriptor` 2.0, `runtime-api` 1.0 and more: see the set |
| [NEO-6M GPS](neo6m/) | `gps fix` | work in progress: tested off the board, not yet run with a GPS | `node-descriptor` 2.1, `runtime-api` 1.0 and more: see the set; the built-in `uart in` node (v0.18.0 or later) |
| [LD2410C](ld2410c/) | `ld2410c` | work in progress: not yet run with a sensor | `node-descriptor` 2.1, `runtime-api` 1.0 and more: see the set |

A set depends on the spec versions it needs, listed in its README and `package.json`, not on a ThingStudio release
([*Publishing add-ons*, "`requires`"](https://docs.thingstudio.net/publishing-add-ons/#requires)). Custom nodes need
the ThingStudio App; ThingStudio Web has none.

## Writing your own nodes

Start with the user guide's [Writing custom nodes](https://docs.thingstudio.net/custom-nodes/) and
[Node conventions](https://docs.thingstudio.net/node-conventions/). Each set here is meant as a worked example, with
a `docs/how-it-works.md` that explains it against the guide. [Wake on LAN](wake-on-lan/docs/how-it-works.md) is one
node and the place to begin; Home Assistant is the larger example.

[`llms.txt`](llms.txt) is the same index for language models: each line goes from what you want to do to the node or
guide that does it.

Every set is laid out the same way:

```
<set>/
  README.md              the set at a glance
  <set>/                 the bundle: what you copy into custom-nodes/ (its README is the user docs)
  docs/                  how-it-works.md, and the set's SPEC.md and vectors/ if it has an external contract
  test/  tools/          development only
```

## Licence

[Apache License 2.0](LICENSE), copyright 2026 Mike Karliner, for everything here except the third-party code that
[`THIRD-PARTY.md`](THIRD-PARTY.md) lists under its own licence (so far vl53l0x's port of Pololu's library: MIT, with
parts BSD 3-clause). Each add-on zip carries `LICENSE`.

## Working on this repo

`AGENTS.md` has the rules: the layout, documentation (`docs/templates/`, checked by `python3 docs/check-docs.py`),
requests to ThingStudio core (`docs/core-requests/`), and third-party code (`THIRD-PARTY.md`).
