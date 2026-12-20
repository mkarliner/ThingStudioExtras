# Wake on LAN: rules for agents

Read the root `AGENTS.md` first: its rules hold here. This file adds only what is particular to this set.

## Status

Compile-checked and vector-tested; the board pass is still to do. Pinned to ThingStudio `main` @ d8b08089 (2026-12-18) and
MicroPython v1.29.0 (0fd6c573). Latest briefing: `docs/working-notes/continuation-briefing.md`.

## Commands

From the repository root, with `$WORK` a work folder outside the repository:

```
bash wake-on-lan/test/setup.sh $WORK
THINGSTUDIO_COMPILE=$WORK/ThingStudio/editor/dist-cli/thingstudio-compile.mjs python3 -B wake-on-lan/test/compile_test.py
python3 wake-on-lan/test/vectors_test.py
MICROPYPATH=wake-on-lan/wake-on-lan/lib $WORK/micropython/ports/unix/build-standard/micropython wake-on-lan/test/vectors_test.py
```

On an empty `$WORK`, `setup.sh` stops twice to print a `git checkout` to run: once when it has cloned ThingStudio,
once when it has cloned MicroPython. Run each, then `setup.sh` again. It then builds ThingStudio (`make`, then
`npm run build:cli` for `thingstudio-compile`) and MicroPython's standard unix port, with the submodules at the
commits the pin records. A build takes a few minutes.

## Interface spec

`docs/SPEC.md`: the payload, the packet, the properties and every error message. `docs/vectors/values.json` checks
`lib/wol_packet.py` against it through `vectors_test.py`, under CPython and MicroPython; run both with any change
to the library or the spec.

## Tools

- `tools/wol-listen.py`: a host-side listener for the board pass. It prints each UDP datagram it gets, and
  "magic packet ok" for a good one. Standard library only, never copied to the board. Port 9 needs `sudo`; or set
  the node's port to an unprivileged one (say 9090) and pass that.

## Secrets

None.

## Hardware

- **Board:** the kitchen-sink C3, on the network the target machine is on.
- The board-pass runbook is in `docs/working-notes/continuation-briefing.md` ("Board pass"): the loopback byte check
  (`examples/wol-loopback.flow.json`, no target machine needed), the broadcast check with `wol-listen.py`, the error
  messages on the console, and a redeploy that must not fail with `EADDRINUSE`.

## Rules for this set

- The node sends to the universal broadcast, 255.255.255.255. Switch to a directed broadcast only if the board pass
  shows the board's stack refuses it, and then as a SPEC change with Mike's permission (design settled
  2026-11-27).
