# A UART used only by custom nodes

**Type: core** (the compiler treats a UART differently when only custom nodes pick it), with a **docs** part (the
settings the built-in UART nodes pass). The UART version of `2026-12-13-i2c-bus-for-custom-nodes.md`: worth fixing
together.
Filed: not yet.

## What we were trying to do

Write `ld2410c`, a custom event source for an HLK-LD2410C radar on one of the board's UARTs (the `ld2410c` set). It picks
the UART with a `configRef` to `thingstudio/config/uart`, and has to both read and write, so it can't sit behind
**uart in**.

## What the user guide says

- *Writing custom nodes*, "Pins and buses": "Pins, ADC, PWM, I2C, SPI and UARTs all work this way", that is, through
  `runtime.shared(kind, key, settings, make)`. The settings the built-in nodes use are listed for pins and the ADC only.
- *UART*, "Behavior": "The UART's pins are claimed like any other pin", "Only one node can read a UART", and
  `runtime.shared('uart', 1)` "raises `KeyError` if no node in the flow uses that UART."
- *UART*, "Errors": no TX or RX pin, a UART the board can't use, two settings with one number, and two readers all "stop
  the deploy".

## What happened

ThingStudio v0.18.0 (ccd913bd), `thingstudio-compile --custom-nodes <dir> --board board:kitchen-sink-c3`, and a custom
event source, with no compile hook, that picks UART 1 on TX 10 and RX 7:

| Flow | With the custom node | With **uart in** instead |
|---|---|---|
| nothing else on the UART | the compiled code (`--out`) has no `machine.UART(`: nothing builds it | built |
| no RX pin | `OK ... 0 warnings` | `error: UART 1 has no RX pin set` |
| UART 0 | `OK ... 0 warnings` | `error: UART 0 can't be used on Kitchen sink ...` |
| a **gpio out** on GPIO 7 | `OK ... 0 warnings` | `error: GPIO 7: gpio_out led sets it up as output, but UART 1 already has it as UART 1 RX.` |
| a **uart in** on the same UART | `OK ... 0 warnings`: two readers | `error: UART 1 reader: only one node can have it` |

The I2C bus is the same at this version: a flow whose only I2C node is a custom one, on a bus with no SCL, compiles
with 0 warnings.

Also, a property the flow file leaves out of a UART config is missing from the dict the custom node gets, so the node
has to know the config's defaults (8 bits, 512 bytes of buffer) for itself.

## What we need

- A UART, or an I2C bus, that a custom node picks through a `configRef` treated like one a built-in node uses: built,
  checked against the board, and its pins claimed.
- A way for a custom node to say it reads the UART, so that "only one reader" covers it.
- The config's defaults filled in before the custom node sees it.
- Until then, or as well: the `settings` the built-in UART nodes pass to `runtime.shared`, in the guide. From compiled
  code they are `(tx, rx, rts, cts, baudrate, bits, parity, stop, rxbuf)`.

The ld2410c node meanwhile builds the UART with the four-argument form and those settings, and its compile hook makes
the checks and claims. It can't check the fixed UART pins of the RP2040 and RP2350: a wrong one shows up only on the
board.
