# How vl53l0x works

## What it does

A polled `source` node that sets up a VL53L0X time-of-flight sensor on the flow's I2C bus and sends one distance, in
millimetres, per interval. The user's view is in the bundle README, [`vl53l0x/README.md`](../vl53l0x/README.md).

It's the example to copy when the hardware has a driver for another platform, here Arduino, and none for
ThingStudio: how to port it so it doesn't block the board, and how to show the port is right without the hardware.

## The files

| File | Job | User guide |
|---|---|---|
| `vl53l0x.node.json` | the descriptor: a source, its output, the I2C bus, profile and interval properties, and a `nodeId` for the status dot | *Writing custom nodes*, "The descriptor", "Sharing a config" |
| `vl53l0x.compile.py` | refuses a missing bus, a bus without pins and a second sensor on a bus; claims the bus's pins; warns about an unwired output | *Writing custom nodes*, "Compile time" |
| `vl53l0x.node.py` | builds the shared bus, sets the sensor up, reads it each interval, and turns failures into a status and one console line | *Writing custom nodes*, "The behavior", "Don't block", "Pins and buses", "Errors" |
| `lib/vl53l0x.py` | the driver, ported from Pololu's vl53l0x-arduino, with every wait made non-blocking | *Writing custom nodes*, "Bundles", "Your own libraries", "Don't block" |
| `LICENSE-vl53l0x-arduino.txt` | Pololu's licence file, MIT and ST's BSD 3-clause, which the ported code must carry | |
| `examples/distance-debug.flow.json` | the sensor wired to a debug node, for the kitchen-sink board | *Writing flows with an AI assistant*, "The flow file" |

Development only: `THINGSTUDIO_VERSION`; `test/setup.sh` and the three version pins; `test/compile_test.py`,
`test/vectors_test.py`, `test/node_test.py` and `test/sensor_model.py`; `test/vectors/reference.json`, made by
`tools/make-reference.sh` from `tools/reference/`.

## Walkthrough

**The descriptor.** A `source` needs `intervalMs` ("Descriptor rules in one place"). The bus is a `configRef` to
`thingstudio/config/i2c-bus`, named `i2cConfigId` as the built-in I2C nodes name it, so a flow author who knows
**bme280** knows this field. `profile` is a `select`, so the editor offers the four values and the compile refuses
any other. `nodeId` gives the Python its own id for `runtime.report_status` ("The descriptor", the `nodeId` kind).

**The compile hook.** In the flow file `i2cConfigId` is the config's id, and `ctx["referencedConfigs"]` holds the
config's properties ("Compile time"). So the hook can check the bus has both pins, and refuse a second vl53l0x on the
same bus by comparing ids across `ctx["nodesOfType"]`, since every VL53L0X answers at 0x29. It also returns `claims`
for the bus's two pins:

```python
claims = [{'resource': 'GPIO %d' % bus[pin], 'use': 'I2C bus %s %s' % (bus_no, pin.upper())}
          for pin in ('scl', 'sda')]
```

Both of those are things the compiler does for a bus a built-in node uses, and doesn't for a bus only custom nodes
use (see Design decisions).

**The node's Python.** Setup builds the bus once with `runtime.shared` ("Pins and buses"):

```python
_i2c = runtime.shared('i2c', _bus_no, (_bus['scl'], _bus['sda'], _bus['freq']),
                      lambda: machine.I2C(_bus_no, scl=machine.Pin(_bus['scl']), sda=machine.Pin(_bus['sda']),
                                          freq=_bus['freq']))
```

Nothing touches the sensor at setup, so a missing sensor can't stop the flow from starting. Each `emit()` is one path
of two named steps: `start` (check the chip, set it up for the profile) when there's no set-up sensor, then `range`
(one measurement). Any failure drops the sensor, reports the dot, prints one line when the news changes, and returns
`None`, so the next interval starts again from `start` ("Errors": return `None` for a reading that can fail now and
then, and raise only for a fault the user has to fix). That's the behaviour the built-in **bme280** documents, so the
two read the same to a user.

**The driver.** `lib/vl53l0x.py` is Pololu's library, function for function. Where Pololu busy-waits on a register
(`while ((readReg(RESULT_INTERRUPT_STATUS) & 0x07) == 0)`), the port waits like this ("Don't block": a fixed
number of tries with `await asyncio.sleep_ms()` between them, then raise):

```python
async def _until(self, step, ready, limit_ms):
    for _ in range(limit_ms // POLL_MS + 1):
        if ready():
            return
        await asyncio.sleep_ms(POLL_MS)
    raise SensorError(step, 'no answer within %d ms' % limit_ms)
```

A measurement first sleeps for the profile's timing budget (20 to 200 ms), then polls. Pololu's arithmetic, the
SPAD selection and the result decoding are plain functions at the top of the file, so the tests can call them
directly.

## Design decisions

- **Port a proven driver, don't write one.** The VL53L0X has no register map in its datasheet: setting it up means
  ST's API, a long tuning table and SPAD and reference calibrations. Pololu's MIT library is the shortest faithful
  version of that and the one most other ports derive from (Mike, 2026-12-13). The port keeps its register sequences
  exactly, so its correctness is Pololu's, and the tests check that.
- **Single-shot, not continuous.** One measurement per interval, started and finished inside `emit()`. The sensor is
  idle between readings and nothing runs on its own, so there's nothing to stop on redeploy and no `register_cleanup`.
- **Every setting, every time.** The sensor keeps its registers through a board reset. Pololu's `init()` doesn't
  reset the VCSEL periods, so after a long-range deploy, a default-profile deploy would keep long-range periods. The
  port writes every profile setting at each set-up instead; a test checks that each profile after each other one ends
  up as if fresh.
- **A user offset, applied in the node.** On the first sensor tried, every reading was about 50 mm long (Mike,
  2026-12-13). The chip holds a factory offset, which neither Pololu's library nor the port touches, and data for a
  further correction, which neither applies. On that sensor the further correction is only 12 mm, so it wouldn't fix
  the error (`tools/read-factory-offset.py` prints both figures). So the node takes an `offsetMm` property and subtracts it in `vl53l0x.node.py`, leaving the driver matching Pololu
  register for register. It also covers what a factory value couldn't: a cover window in front of the sensor.
- **No address property.** A VL53L0X always starts at 0x29; changing it needs the XSHUT pin wired, to bring sensors up
  one at a time. Without that, an address property would only invite a wrong value. One sensor per bus is enforced at
  compile time instead.
- **Range status, not just the number.** The sensor reports a status with each measurement. A reading is sent only
  when the status is "range complete" (11, as ST's API names it) and the distance is below 8190; Pololu's library
  returns the number alone.
- **The I2C bus, within what's documented.** The user guide's example for a custom node on a shared bus,
  `runtime.shared('i2c', properties['bus']['bus'])` ("Sharing a config"), only fetches a bus something else has built.
  In a flow where this is the only I2C node, the compiled flow (`thingstudio-compile --out`) shows nothing builds it,
  and the [I2C bus](https://docs.thingstudio.net/nodes/i2c-bus/) page says the call then raises `KeyError`. So the node
  builds the bus itself with the four-argument `runtime.shared`, which the guide documents. The settings must match
  what the built-in nodes pass, or a flow with a **bme280** on the same bus stops; the guide doesn't give them, and
  `(scl, sda, freq)` is what a bme280 flow's compiled code shows. The same gap leaves a bus used only by custom nodes
  without the compiler's pin check and pin claims, so the compile hook adds both. Both are in the request
  `docs/core-requests/2026-12-13-i2c-bus-for-custom-nodes.md`.
- **The status dot, plus a console line.** The built-in I2C nodes show a reason beside the dot ("no reply at 0x76");
  the guide documents `runtime.report_status(id, status)` with no text. So the node sets the dot and prints the reason
  once. `docs/core-requests/2026-12-13-report-status-text.md` asks for the text to be documented.

## Testing

Three levels, as `docs/testing-custom-nodes.md` in the repository describes:

1. **Compile** (`test/compile_test.py`, 18 cases): the example, every profile and an offset clean; no bus, no SCL, no SDA, two
   sensors on a bus and a pin taken from the bus refused with their messages; two sensors on two buses, and a
   **bme280** on the same bus, clean; the unwired warning.
2. **Off the board**, under the MicroPython unix port and Python 3:
   - `test/vectors_test.py` checks the port against Pololu's own code. `tools/make-reference.sh` compiles Pololu's
     library on a computer, with stub `Arduino.h` and `Wire.h`, against a small simulated sensor, and records what it
     leaves in the sensor's registers for each profile, and its timeout arithmetic for a spread of inputs. The test
     runs the port against the same simulated sensor in Python (`test/sensor_model.py`) and compares every
     register. It also checks the failures: no sensor, the wrong chip, a sensor that never finishes (within 500 ms,
     with another task still running), and the readings that mean no distance.
   - `test/node_test.py` runs `vl53l0x.node.py` as the guide describes a node's Python running, with doubles for
     `runtime` and `machine`, and checks every status and console line, and that the node recovers.
3. **On a board:** run with a sensor on the kitchen-sink board; the full pass is still to do. The runbook is in the
   latest briefing.

The simulated sensor finishes everything at once and is only as right as its few rules; it can't show timing, noise,
or that the range status is read correctly from a real chip. That's the hardware pass.

## Making your own from this

For another I2C sensor with a driver for another platform:

1. Copy the bundle folder and rename the files, the `type`, and the messages.
2. Port the driver into `lib/`, keeping its register writes as they are. Replace each wait on the device with a
   bounded `_until`, and each fixed delay with `await asyncio.sleep_ms()`.
3. Keep `node.py`'s shape: build the bus in setup, touch the device only in `emit()`, one named step at a time, and
   return `None` after reporting a failure.
4. Keep the compile hook's bus checks and claims until the core request is answered, and change the address rule
   to your device's.
5. Build the reference: stub the platform's I/O, model just enough of the device for the driver to finish, and
   compare registers. A port that matches the original register for register is as right as the original.
