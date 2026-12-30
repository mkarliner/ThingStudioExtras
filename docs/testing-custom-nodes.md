# Testing custom nodes

How to show that a set of custom nodes works: first that every flow using them compiles or is refused as it should
be, then that their logic gives the right answers, then that they do the job on a board. Each level catches what the
one before can't. It's written for anyone writing custom nodes, people and AI assistants alike, and uses only what
the ThingStudio user guide documents. Read it beside the guide's
[Writing custom nodes](https://docs.thingstudio.net/custom-nodes/) and
[Check a flow without the editor](https://docs.thingstudio.net/check-a-flow/).

## What you need

- **`thingstudio-compile`**, the check command. The installed ThingStudio App doesn't include it yet: build it from a
  source copy of ThingStudio as *Check a flow without the editor*, "Build it", says. Build it outside your node
  folder and outside `~/.thingstudio/`, and note the ThingStudio commit you built: your tests are against that build.
- **Your bundle**, laid out as *Writing custom nodes*, "Bundles", describes, with an `examples/` folder of flows.
- For level 2, **MicroPython's unix port**, at the release your boards run, and Python 3.

## 1. Compile: every flow your nodes should accept or refuse

`thingstudio-compile` loads custom nodes the way the editor does, runs their compile hooks, compiles the flow and
checks the generated MicroPython's syntax (*Check a flow without the editor*, "What it checks"). So a flow run through
it tests your descriptor and your compile hook for real. Install the bundle the way a user does, by copying the
bundle folder into a custom-nodes folder of its own, and pass that folder with `--custom-nodes` (*Writing custom
nodes*, "Errors", "Without the editor").

Cover, as one case each:

- **The flow that should work**, compiled with `--strict` so a warning fails it too (*Check a flow without the
  editor*, "Options").
- **Every flow your compile hook should refuse**, with the exact message the user will see. Each error your hook
  raises (*Writing custom nodes*, "Compile time") is a case: a missing setting, a value out of range, a board without
  the capability the node needs, two nodes where only one is allowed.
- **Every warning**, with its message.
- **Every example flow**, compiled clean on the board it's for. The examples are what users, and AI assistants, copy,
  so each one must be known to work.

Check a case by the exit code (0 a valid flow, 1 a flow with errors, 2 a bad command or unreadable file: *Check a flow
without the editor*, "Use it") and by the messages in the output. Your own messages are yours to match word for word;
don't depend on the exact wording of ThingStudio's built-in messages unless the guide gives it.

**Building test flows.** The flow file's shape is in the user guide's
[Writing flows with an AI assistant](https://docs.thingstudio.net/ai-authoring/), "The flow file": `formatVersion`,
`flowName`, `nodes` (`id`, `type`, `properties`), `edges` (`[fromId, outputNumber, toId, inputNumber]`, ports from 0),
`configs` and `layout`. Take a built-in node's type, properties and defaults from `thingstudio-compile --describe
<kind>` or the [node catalog](https://docs.thingstudio.net/nodes-catalog/), never from memory. A custom node's `type`
in a flow is the `type` in its descriptor. The guide doesn't say so yet: that is a docs request to ThingStudio.

**A harness to copy.** `docs/templates/compile_test.py` in ThingStudioExtras does all of this with the Python standard
library: it installs the bundle into a scratch custom-nodes folder, compiles each example clean, runs a table of cases
(the flow, whether it should compile, the messages it must give, whether it must be clean), and fails if an example
flow isn't in its list. Copy it into your set's `test/`, set the board, list the examples and fill in the cases.

**What this level can't tell you** (*Check a flow without the editor*, "What it doesn't check"): whether WiFi or MQTT
credentials work, what your node's Python does when it runs (it is checked for syntax only), and how the board
behaves. That's levels 2 and 3.

## 2. Your logic, off the board

Keep the `.node.py` thin: it reads its properties, takes messages and calls functions. Put the logic, such as parsing
a payload, building a packet or a message, or checking a value, in a library in the bundle's `lib/` folder (*Writing
custom nodes*, "Bundles" and "Your own libraries"), as plain functions that take values and return values. Then test
those functions where they're quick to run:

- **Write the cases down as data.** A JSON file of inputs and the exact outputs or error messages expected (a set of
  "vectors"). If your nodes talk to something else, such as a protocol or another program, write that contract down
  as a spec, and make the vectors its examples. The vectors then check the code against the spec, and a change to
  either shows up.
- **Run them under MicroPython's unix port**, the interpreter your board runs (`MICROPYPATH` to your `lib/`), and under
  Python 3 too if the code allows. The unix port has no frozen modules unless you build them; put its `extmod` folder
  on `MICROPYPATH` for `asyncio`. Its floats are double precision where many boards' are single, so check float
  results on a board as well.
- **Test code that uses ThingStudio's own modules** (*Writing custom nodes*, "Libraries you can import", such as the
  flow's WiFi and MQTT client) against doubles: small stand-ins written from what the guide says each function does,
  and no more. Make a double strict where the guide is (a wrong argument type, a call in the wrong order fails the
  test). If your code needs behaviour the guide doesn't describe, that's a question for ThingStudio, not a double.
- **Don't block** (*Writing custom nodes*, "Don't block"): where your node waits on something, a test that runs its
  coroutine under the unix port's `asyncio` with a double that never answers shows whether it gives up in time.

## 3. On a board

A board pass shows what neither level above can: the real network, the real hardware, memory, timing and power.

- **Make a self-checking flow where you can.** One where the board does the job and observes the result, and reports
  pass or fail somewhere a person or a script can read it (a debug node, a console line, an MQTT topic). For example, a
  node that sends a packet, with a UDP listener in the same flow that receives it and shows its bytes.
- **Use a small host-side tool where the result is off the board**, such as a listener that prints what it receives.
  Keep it out of the bundle.
- **Write the pass down as a runbook** before you start: which board and runtime, which flows, what each should show,
  every error message to provoke on the console (a bad payload, the network down), and a redeploy of the same flow,
  which shows that your node releases what it holds (*Writing custom nodes*, "Cleanup").
- **Record what happened**, with the board, the runtime and the ThingStudio version, beside the tests.

## What not to do

- **Don't test against ThingStudio's source.** Test against a build of it, as a user would. Its code, tests and
  fixtures aren't documentation: behaviour that only they describe can change without notice.
- **Don't write doubles for undocumented behaviour.** Ask ThingStudio to document it, and test what the guide says
  meanwhile.
- **Don't install test builds into `~/.thingstudio/`.** Build and test in a work folder of their own, so the
  ThingStudio you use day to day isn't touched.

## In ThingStudioExtras

Every set here follows these levels; each set's `AGENTS.md` has its commands, and its `docs/how-it-works.md` its
"Testing" section.

| Level | `wake-on-lan` | `home-assistant` | `esp32-cam` | `vl53l0x` | `neo6m` | `ld2410c` |
|---|---|---|---|---|---|---|
| 1. Compile | `test/compile_test.py` | `test/compile_test.py` | `test/compile_test.py` | `test/compile_test.py` | `test/compile_test.py` | `test/compile_test.py` |
| 2. Off the board | `test/vectors_test.py` against `docs/vectors/` (SPEC) | `test/vectors_test.py` (SPEC), `test/mqtt_test.py` with `test/doubles/` | none: no library | `test/vectors_test.py` against the original Arduino library (`tools/make-reference.sh`), `test/node_test.py` with doubles | `test/vectors_test.py`, `test/node_test.py` with a double, also with 32-bit floats | `test/vectors_test.py` against `docs/vectors/` (SPEC), `test/node_test.py` with a simulated sensor |
| 3. On a board | `examples/wol-loopback.flow.json`, `tools/wol-listen.py`, runbook in its briefing | plan task 1.9 in its briefing, `tools/ha-cleanup.py` | the example flow, done 2026-12-06 | runbook in its briefing, not done yet | `examples/gps-selftest.flow.json`, runbook in its briefing, not done yet | `examples/presence-test.flow.json`, runbook in its briefing, not done yet |

`docs/check-docs.py` fails when a set's `test/compile_test.py` doesn't name every one of its example flows.
