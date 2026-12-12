# Compile-time warnings for the commonest custom-node mistakes

**Type: core.** Status: filed 2026-12-12 as https://github.com/mkarliner/ThingStudio/issues/40. Mike is
implementing it in ThingStudio.

## What we were trying to do

Write custom nodes as an outside author, or an AI assistant acting for one, would: from the user guide, then check
them with the check command (`thingstudio-compile --custom-nodes <dir>`) before going near a board. On 2026-12-12 we
had small open-weight models (Qwen4-35B-A3B, Gemma-4-26B-A4B) write a VL53L0X distance node nine times. Several of
the nodes compiled clean, yet would block the board, fight another node for the I2C bus, or not run at all. Every
mistake below is one the guide warns about, so the docs aren't the problem. The authors hadn't read that part, or
didn't apply it. A warning at check time reaches the author at the point they make the mistake, and teaches the rule
faster than the guide can.

## What the user guide says

*Writing custom nodes* (https://docs.thingstudio.net/custom-nodes/):

- "The behavior": "Define exactly one top-level function, named for your node's `kind`": `run(msg, properties)` for
  a transform or sink, `emit(properties)` for a source.
- "Don't block": "Wait with `await asyncio.sleep_ms(...)`, never `time.sleep()` or `time.sleep_ms()`", "Never
  wait for a device without a limit", and "When you port an existing MicroPython driver, search it for `sleep` and
  for loops that wait on the device."
- "Pins and buses": "Get a pin or bus with `runtime.shared(kind, key, settings, make)`, not by building it
  yourself."
- "Libraries you can import" and "Your own libraries": what is sent to the board with the flow.

*Check a flow without the editor* lists `--strict` (warnings fail the check) and `--json`.

## What happened

We took one good node (it scores 11/11 against a fake VL53L0X and compiles with 0 warnings), planted one mistake
in each copy, and compiled each with `--board board:kitchen-sink-c3 --custom-nodes <copy>` and the node's own
example flow. Every one passes with 0 warnings:

```
time.sleep(0.05) at the top of emit()                  OK ... 0 warnings
utime.sleep_ms(50) at the top of emit()                OK ... 0 warnings
_i2c = machine.I2C(0, sda=..., scl=...) in setup       OK ... 0 warnings   (instead of runtime.shared('i2c', ...))
import ts_ha  (another bundle's library)               OK ... 0 warnings
a source with run(msg, properties) and no emit()       OK ... 0 warnings
```

Checked with a `thingstudio-compile.mjs` built 2026-12-06. Not yet checked on v0.17.3 (a09d3432): the release
tarball has no check command (its `thingstudio` is the editor's backend only), and *Check a flow without the
editor* says to build `dist-cli/thingstudio-compile.mjs` from a checkout (`npm run build:cli`). So the next step is
either the editor's compile in v0.17.3 or a CLI built from the v0.17.3 tag. (Related:
`2026-11-26-compile-cli-for-installed-users.md`.)

How often each one turned up in the nine runs (and in our own reference nodes):

| Mistake | Seen in |
|---|---|
| `time.sleep` / `sleep_ms` in a node or its driver | a straight port of a published MicroPython VL53L0X driver, wrapped as a node: its init and reads sleep. The guide's own porting advice is about this case. |
| A loop in `emit()` that polls the device with no `await` | one run: up to 2,000 reads of the status register in a row. On the board that holds the loop for the whole ~33 ms conversion, every reading. |
| Builds its own `machine.I2C` | two runs, one of them a new bus on every reading. |
| Imports a module that won't be on the board | two runs: `import ts` (no such module) and `import ts_ha` (another bundle's library). |
| Wrong entry point for the kind | one run: a `source` with `run(msg, properties)` and no `emit`. |

## What we need

**Scope (Mike, 2026-12-12):** cheap checks for mistakes specific to ThingStudio nodes (async, the entry point,
shared buses, properties, `msg` shape, what is on the board), not a general Python linter. The bigger job, loading
each node in the bundled MicroPython with fake hardware so setup errors show at check time, is wanted later and
not part of this request.

**Where:** in the check command itself (so the editor's compile gets it too), as its own lint stage. Each rule has
an id, a severity and a link to the guide section, and a comment like `# ts: allow <id>` suppresses it on one line.
Also a bundle mode: `--custom-nodes <dir>` with no flow lints every node in the bundle. Only certain failures are
errors (wrong entry point, an undeclared property used with a constant key); everything else is a warning, which
`--strict` fails on.


The check command (and the editor's compile, which shares it) to warn about these, naming the node and file, with
a line on the right way and a pointer to the guide's section. For example:

1. **Blocking sleep:** a call to `time.sleep`, `time.sleep_ms`, `time.sleep_us` (or `utime.`) in a `.node.py` or
   in the bundle's own libraries.
   `warning: node tof (vl53l0x/distance): vl53l0x.node.py line 31 calls time.sleep_ms(), which stops every other
   node on the board while it waits -- use await asyncio.sleep_ms() (Writing custom nodes, "Don't block")`.
   In a library function that isn't `async`, say that the wait has to move up into `emit()`/`run()`, or into an
   `async` function the node awaits.
2. **A loop with no `await` in `run()`/`emit()`:** a `while` or `for` in the body of the entry point (not in
   setup) with no `await` inside, which can stall the loop. Probably a warning only when the loop calls into a
   bus or pin, to keep noise down.
3. **Building a bus or radio:** `machine.I2C(`, `machine.SoftI2C(`, `machine.SPI(`, `bluetooth.BLE(` anywhere but
   inside a `make` argument to `runtime.shared(...)`. Point to "Pins and buses" (and `ts_ble.radio()` for BLE).
4. **An import that won't be on the board:** a module that is neither firmware, a library ThingStudio sends ("Libraries
   you can import"), nor in the bundle's own libraries. If it names another bundle's library, say which one.
5. **The entry point for the kind:** a `source` with no `emit`, a `transform`/`sink` with no `run`, or both. This
   one could be an error: as it stands the node can't run.

These are warnings, so `--strict` (or an AI assistant told to reach 0 warnings) fails on them, and an author with
a real reason can still go ahead. Text checks are enough: the aim is the common case, not proof.

## More checks of the same kind (tested the same way, 2026-12-12 build)

A real syntax error in a `.node.py` is caught already (mpy-cross on the generated code), and so is a `match`
statement. These pass with 0 warnings:

| Planted in the good node | Result | Seen today | Guide section |
|---|---|---|---|
| `properties['component']`, not a property in the descriptor | OK, 0 warnings | two runs (copied from another bundle) | "The descriptor" |
| a source's `return {'payload': mm}` with no `topic` | OK, 0 warnings | two runs | "The behavior": "The key is required" |
| `global _sensor` inside `emit()` | OK, 0 warnings | one run | "`nonlocal`, not `global`" |
| `def emit(...)` without `async` | OK, 0 warnings | | "The behavior" |
| `emit()` that returns nothing | OK, 0 warnings | | "The behavior": a source "must return a `msg`" |
| a syntax error in the bundle's own `lib/` module | OK, 0 warnings | | "Your own libraries" |
| `import busio`, `import board` (CircuitPython), `from typing import Optional`, `import dataclasses` | OK, 0 warnings | one run used CircuitPython's `writeto_then_readfrom` | "Libraries you can import" |
| `while not ready(): pass` in `emit()` | OK, 0 warnings | one run (a `for` loop) | "Don't block" |

So, in addition to the five above:

6. **Undeclared property:** `properties['x']` (a constant key) where the descriptor has no property `x`. Probably an
   error: it raises `KeyError` on the board.
7. **`msg` without `topic`:** a dict literal returned from `run()`/`emit()` that has `payload` and no `topic`.
8. **`global` in the entry point:** point to "`nonlocal`, not `global`".
9. **Entry point not `async`**, or a source's `emit()` with a bare `return`, or none at all.
10. **The bundle's own libraries through mpy-cross too**, naming the library file and line. Today only the generated
    flow is compiled.
11. **Error locations:** mpy-cross's error names `/in.py, line 66` of the generated program. It should name the node,
    its `.node.py` and the line in that file, since the author has never seen `/in.py`.
12. **Modules MicroPython doesn't have:** `typing`, `dataclasses`, `threading`, `smbus2`, CircuitPython's `board` and
    `busio`, `adafruit_*`. A short list catches most ports from CPython or CircuitPython.

Possible second step, not needed for this request: the board reports a node whose `run()`/`emit()` held the event
loop for longer than some limit (say 50 ms), naming the node. That catches the busy-polling loop that a text
check might miss.
