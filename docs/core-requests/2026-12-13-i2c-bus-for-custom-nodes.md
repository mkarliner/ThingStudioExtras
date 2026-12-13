# An I2C bus used only by custom nodes

**Type: core** (the compiler treats a bus differently when only custom nodes pick it), with a **docs** part (the
guide's example for a custom node on a shared bus, and the settings the built-in I2C nodes pass).
Filed: not yet.

## What we were trying to do

Write `vl53l0x`, a custom `source` node for a VL53L0X distance sensor on the flow's I2C bus (the `vl53l0x` set). It
picks the bus with a `configRef` to `thingstudio/config/i2c-bus`, as the guide says, and should share the bus with
built-in I2C nodes such as **bme280**.

## What the user guide says

- *Writing custom nodes*, "Sharing a config": "a custom I2C node can join the same bus a built-in `i2c`/`bme280`
  node uses", with `_i2c = runtime.shared('i2c', properties['bus']['bus'])  # the flow's shared bus, by its number`;
  and "keep the same `runtime.shared` key a built-in would use so a clash is reported, not silently shared."
- *Writing custom nodes*, "Pins and buses": `runtime.shared(kind, key, settings, make)`; different `settings` from a
  later node stop the flow. The settings the built-in nodes use are listed for pins and the ADC, not for I2C.
- *I2C bus*, "Behavior": "The bus's two pins are claimed like any other pin", and `runtime.shared('i2c', 0)` "raises
  `KeyError` if no node in the flow uses that bus." "Errors": "No SCL or SDA pin: `I2C bus 0 has no SCL pin set`."

## What happened

With ThingStudio v0.17.3 (a09d3432) and the vl53l0x bundle, a flow with one custom node on bus 0 and nothing else on
the bus:

1. **Nothing builds the bus.** `thingstudio-compile --custom-nodes <dir> --board board:kitchen-sink-c3 --out a.py
   a.flow.json` gives code in which the only I2C call is the custom node's own `runtime.shared('i2c', 0)`. Per the
   I2C bus page that raises `KeyError` on the board. With a **bme280** added on the same bus, the bme280's setup
   builds it with `runtime.shared('i2c', 0, (scl, sda, freq), lambda: machine.I2C(...))`. So the guide's example
   only works when a built-in node is on the bus too, and the order of setup decides whether it does.
2. **No pin check.** The same flow with the bus config's `scl` removed compiles: `OK  noscl.flow.json: 2 nodes, 1
   wires, 1 configs, 5012 bytes of MicroPython, 0 warnings`. With a bme280 instead of the custom node it's refused:
   `error: I2C bus 0 has no SCL pin set`.
3. **No pin claims.** The same flow plus a `gpio_out` on GPIO 5 (the bus's SCL) compiles with 0 warnings. With a
   bme280 instead: `error: GPIO 5: gpio_out led sets it up as output, but I2C bus 0 already has it as I2C bus 0 SCL.`

## What we need

- A bus that a custom node picks through a `configRef` treated like one a built-in node uses: built, checked and its
  pins claimed. Then the guide's two-argument example is right as it stands.
- Until then, or as well: the guide to give the `settings` the built-in I2C nodes pass to `runtime.shared` (and SPI's),
  so a custom node can build the bus itself without clashing, and to say the two-argument form needs something else
  to have built the bus.

The vl53l0x node meanwhile builds the bus with the four-argument form, using `(scl, sda, freq)`, as the bme280's
compiled code shows, and its compile hook checks the pins and claims them itself. Its compile tests include a bme280
on the same bus.
