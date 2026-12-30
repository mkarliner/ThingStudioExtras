# How neo6m works

For someone writing their own custom nodes. Read it beside the user guide's
[Writing custom nodes](https://docs.thingstudio.net/custom-nodes/): each part names the section it follows.

## What it does

`gps fix` is a transform. Lines of GPS text go in, and one position per second comes out. The user's view is the bundle
[README](../neo6m/README.md).

It's the example to copy when a built-in node already talks to the hardware and what's missing is making sense of what
the hardware says.

## The files

| File | Job | User guide |
|---|---|---|
| `gps_fix.node.json` | the descriptor: a transform with one input and two outputs | *Writing custom nodes*, "The descriptor" |
| `gps_fix.node.py` | takes each message, passes the line on, reports the status, routes the result to the outputs | *Writing custom nodes*, "The behavior", "Errors" |
| `lib/nmea_fix.py` | reads the sentences and pairs them: plain functions and one class, no imports | *Writing custom nodes*, "Bundles", "Your own libraries" |
| `examples/*.flow.json` | a GPS wired to debug nodes, and a self-test that needs no GPS | *Writing flows with an AI assistant*, "The flow file" |

Development only: `THINGSTUDIO_VERSION`, `package.json`, and `test/`.

There's no compile hook: the node has no pins, no config and no settings to check. The UART's pins are claimed by
**uart in**.

## Walkthrough

**The descriptor.** A transform may have more than one output. Port names must be identifiers, so the second is
`has_fix`, not `has fix`: `thingstudio-compile` refused the space.

**A line arrives.** `run` checks it's text, then hands it to the reader made once at setup:

```python
_reader = FixReader()
...
fix, has_fix = _reader.feed(line)
```

Top-level code runs once per node, so two `gps fix` nodes have a reader each.

**The library.** `fields()` checks the `$`, the `*` and the checksum, and splits the sentence. `feed()` keeps the latest
RMC and GGA, and when both have the same time, `make_fix()` builds the message. Order doesn't matter, and a lost
sentence costs only its own second.

**The outputs.** `run` returns a list with one entry per output, `None` for nothing. Most lines complete nothing, so
most calls return `None`.

## Design decisions

- **Build on the built-in node.** The guide documents **uart in** and doesn't say how a custom node would claim a UART.
  A parser downstream of it needs neither, and also works on lines from anywhere else, which is what makes the self-test
  possible.
- **One message per instant, not per sentence.** Half a position isn't useful, and making the user join them would be
  the same work in every flow.
- **No fix, no message.** An old position would look like a new one. The second output says when it stops.
- **Bad input isn't an error.** A node error stops the chain until the next deploy (*Debugging*, "Reading a node
  error"). One burst of noise would silence a GPS for good, so noise turns the status dot and prints one line, and the
  next good sentence clears it. Only a payload that isn't text is raised: that's a mistake in the flow.
- **Whole numbers until the last step.** Many boards have 32-bit floats. `degrees()` turns `5128.61400` into a whole
  number of hundred-thousandths of a minute and divides once, so it rounds as little as such a float allows.
- **The input is `any`, not `string`.** With `string`, the compile would refuse a **uart in** set to bytes, but also
  refuse every function node, whose output is `any`. The self-test needs one, so bytes are caught on the board instead.
- **One value in `payload`, the rest as named fields**, as
  [Node conventions](https://docs.thingstudio.net/node-conventions/) asks. The value here is a position, so it's a pair.

## Testing

- **Compile** (`test/compile_test.py`): both examples, each output wired alone, another board, and the GPS's pins being
  claimed.
- **Vectors** (`test/vectors_test.py`): `lib/nmea_fix.py` against `test/vectors/lines.json`: the two example sentences
  in u-blox's specification, and sequences of made-up lines with what each should give.
- **Node** (`test/node_test.py`): the node's Python with a stand-in for `runtime.report_status`, and the self-test
  example's own function code.
- The last two run under Python 3 and MicroPython's unix port, including a build with 32-bit floats.
- **Not tested yet:** a real GPS. The runbook is in the latest briefing in `working-notes/`.

## Making your own from this

For any device that sends lines of text over a UART:

1. Copy the bundle, rename the files, and give the descriptor a `type` in your own namespace.
2. Replace `lib/nmea_fix.py` with a reader for your device, keeping the shape: `feed(line)` gives a result or nothing,
   and `problem` says what's wrong.
3. Write the lines your device sends as vectors, and include cut-off and corrupt ones.
4. Make a self-test flow that feeds the node its lines from a function node.
