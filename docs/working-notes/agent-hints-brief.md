# Brief: improve AGENTS.md and the LLM hints (2026-12-11)

Agents come to this repo for three things:

1. **To work on it:** Claude sessions now, and Mike's local LLM later. AGENTS.md serves them (Part A).
2. **To make their own custom nodes,** using our sets as worked examples, and then **write test flows** that prove
   the nodes compile and work. Today they have the `how-it-works.md` files and nothing pointing to them (Part B).
3. **To use our nodes** in a flow someone asked for (Part B).

Readers 2 and 3 may be outside agents that never see AGENTS.md, so Part B has to work from the published files
alone. This brief is a plan. Nothing in it has been done yet.

Work as AGENTS.md says: you are a ThingStudio user, you cite only the published user guide, docs change in the same
commit as the behaviour, and git commands go to Mike.

## Part A: AGENTS.md for agents working on the repo

1. **Start-of-session checklist** (new section, near the top):
   - Read the set's `README.md`, then its latest briefing.
   - Run `git status` and `git diff --stat`, and compare file times with `date`, to spot another session's
     uncommitted work before you edit. Leave that work alone and say so.
   - Rebuild the pinned ThingStudio and MicroPython with the set's `test/setup.sh`, in the session's own workspace.
2. **Before-you-finish checklist** (new section): run `python3 docs/check-docs.py`, run the set's tests and SPEC
   vectors, update the briefing, list the toolchains used (the supply-chain rule), and hand over the commit commands.
   These steps are spread across several sections today. Gather them here and point back to the rules.
3. **Commands section:** one block listing the real entry points: `<set>/test/setup.sh`, `compile_test.py`,
   `vectors_test.py`, `mqtt_test.py`, `docs/check-docs.py` and `thingstudio-compile --describe <kind>`, each with a
   one-line purpose. Check every line by running it. Don't copy them from the briefings.
4. **A short AGENTS.md per set:** most agents read the AGENTS.md nearest the file they are working on, so a set's
   own rules can go in `<set>/AGENTS.md`: its SPEC and vectors, its tools, its secrets (`env.sh` is HA's), and
   hardware notes. The root file keeps the repo-wide rules. Each set file opens with "Read the root AGENTS.md first".
   Add the file to `docs/templates/` and the layout block, and have `check-docs.py` require it.
5. **Separate rules from history:** a rule states the current practice. Move dated history to the working notes:
   the Phase 0 paragraph, and the "not yet in the copy shipped with 0.17.1" caveat once a release ships the guide
   text. Keep the "(Mike, date)" stamps that say where a rule came from.
6. **Standard briefings:** today there are `briefing.md`, `phase-1-briefing.md` and `continuation-briefing.md`. Add
   `docs/templates/briefing.md` with these headings: status, decisions, findings, toolchains fetched, next steps,
   blocked on. Name new briefings `briefing-YYYY-MM-DD.md` and keep the old ones as they are.
7. **Keep AGENTS.md usable by any tool:** it must make sense to a model with no Claude tools (Mike's local LLM).
   Anything specific to the Claude sandbox stays in CLAUDE.md, as it does now. Check that no Claude tool name, skill
   or MCP detail has leaked into AGENTS.md.
8. **Length:** the root file is 159 lines now. Aim to keep it about the same once 1 to 3 are added, by moving the
   per-set material out (4) and the history out (5).

## Part B: hints for LLMs making custom nodes, testing them, and using ours

### B1. `llms.txt`: one line per node, from intent to node to docs

Core's https://docs.thingstudio.net/llms.txt has a `## Node reference` section with one line per built-in node, in
this format:

    - [timer](https://docs.thingstudio.net/nodes/timer/index.md): Sends a count that goes up by one at a fixed interval.

Extras gets a matching `llms.txt` at the repository root, so an LLM that has found core's file can find ours the
same way. It has two halves: **making nodes** (for reader 2) and **nodes** (for reader 3). Each line leads with the
intent, so a model looking for "how do I wake a PC" finds the node, and one looking for "how do I write a node that
sends UDP" finds the worked example:

    - Wake a computer on the LAN -> [wol](<docs URL>): Sends a Wake-on-LAN magic packet.

Rules:
- **Match core's format** once core's intent table exists: Mike says the main repo will have one. Until then use
  the format above, and change it to core's in one commit when core publishes.
- **Generate it, don't hand-write it.** `docs/make-llms-txt.py` (stdlib only) builds it from the descriptors (the
  node label and the first sentence of `description`) plus an intent phrase per node. `check-docs.py` fails when the
  committed file differs from the generated one, so the file can't drift.
- **Where the intent phrase lives:** a node descriptor can hold only the fields the user guide documents, so don't
  add an `intent` key. Mike to choose between: (a) a small `docs/node-intents.json` (node kind to phrases, more than
  one allowed), which the check requires to cover every node; or (b) a line in each bundle README in a fixed form.
  (a) is simpler to check. (b) travels with the bundle.
- **Links are absolute URLs** to the bundle docs on GitHub (`https://github.com/mkarliner/ThingStudioExtras/blob/main/...`),
  pointing at the node's own page where there is one (`<set>/<set>/docs/<node>.md`) and otherwise at the bundle
  README. Use raw URLs if the docs check finds that models read them more reliably. Pick one form and use it
  throughout.
- **Group by set**, with a heading for each set, plus a line saying custom nodes need the ThingStudio App and
  installing means copying the bundle folder into `~/.thingstudio/custom-nodes/`.
- **Home Assistant:** core's llms.txt already lists the `ha` nodes, and our set is frozen while it moves into core.
  List it with one line pointing to core's pages, not seven duplicate lines. Mike to confirm.

Draft content, from the current descriptors. The intent phrases are proposals for Mike to edit:

    # ThingStudioExtras
    > Optional custom nodes for ThingStudio. Needs the ThingStudio App. Install a set by copying its bundle
    > folder into ~/.thingstudio/custom-nodes/ and clicking Reload custom nodes.

    ## Making your own custom nodes
    - Learn how a custom node is built -> [Writing custom nodes](https://docs.thingstudio.net/custom-nodes/)
    - Copy a small worked example (one node, UDP, a compile hook, a library) -> [wake-on-lan: how it works](.../wake-on-lan/docs/how-it-works.md)
    - Copy a larger worked example (several nodes sharing a config node and MQTT) -> [home-assistant: how it works](.../home-assistant/docs/how-it-works.md)
    - Use non-stock firmware and a board's hardware from a node -> [esp32-cam: how it works](.../esp32-cam/docs/how-it-works.md)
    - Don't block the event loop -> [Don't block](https://docs.thingstudio.net/custom-nodes/#dont-block)
    - Write and check test flows for a node -> [Testing custom nodes](.../docs/testing-custom-nodes.md) (see B4)
    - Document a node set -> [templates](.../docs/templates/)

    ## Wake on LAN
    - Wake a computer on the LAN -> [wol](.../wake-on-lan/wake-on-lan/README.md): Sends a Wake-on-LAN magic packet.

    ## ESP32-CAM
    - Take a photo with the board's camera -> [camera snapshot](.../esp32-cam/esp32-cam/README.md): Takes a JPEG
      snapshot for each message and sends it on as bytes. Needs the micropython-camera-API firmware.

    ## Home Assistant
    - Show a board in Home Assistant -> see core's Home Assistant nodes in https://docs.thingstudio.net/llms.txt

Check each worked-example line against the set's `how-it-works.md` before publishing: the phrases above say what
each example teaches, and are guesses until checked against each file.
The "making nodes" half is hand-written, not generated, and short.

### B2. A section in each bundle README for LLMs that write flows

The bundle README is what another LLM reads. Add a short section with a fixed heading (proposed: "For flow
authors and LLMs") to `docs/templates/bundle-README.md` and to each set, containing:
- each node's kind as `thingstudio-compile` knows it, its ports, and its exact property names and defaults, taken
  from the descriptor, never retyped by hand (a generated block, checked like the llms.txt);
- one minimal working flow (`.flow.json`) from `examples/`, by path;
- the rules an LLM is likely to get wrong (for example "one ha device per flow", or "the camera needs non-stock
  firmware").

Keep it short. The full docs are one link away.

### B3. The core requests that would make B1 and B2 less necessary

`docs/core-requests/2026-11-26-describe-custom-nodes.md`: if `thingstudio-compile --describe` covered installed
custom nodes, an LLM could get exact property names from the tool, as it already can for built-in nodes. Check its
status first. If it has landed, B2's generated block can point to `--describe` instead of repeating the descriptor.
Also check `2026-11-26-compile-cli-for-installed-users.md`: B4 depends on an author having `thingstudio-compile`
without a core checkout.

### B4. Testing custom nodes: a guide and a copyable harness

An agent that has made a node needs to prove it, first by compiling flows and then on a board. Our sets already do
this (`<set>/test/compile_test.py`, `vectors_test.py`, the `wol-loopback` example), but nothing explains the pattern
to an outsider. Add:

- **`docs/testing-custom-nodes.md`**: how to test a node set, in three levels, each citing the user guide by page and
  section:
  1. *Compile*: run flows through `thingstudio-compile` (user guide, "Check a flow without the editor") with the
     bundle installed the way a user installs it. Cover a good flow, each misconfiguration the node should reject
     (with the exact error the test expects), and each warning.
  2. *Library logic off the board*: pure functions in the bundle's `lib/` tested under MicroPython's unix port
     against vectors (`vectors/`), as `wake-on-lan` and `home-assistant` do.
  3. *On a board*: a self-checking flow where the board does the thing and observes the result (`wol-loopback`
     sends a packet and listens for it), reporting pass or fail somewhere a person or script can read.
  It also says what an agent must not do: write test doubles for undocumented core behaviour (that is a core
  request), or test against a core checkout.
- **`docs/templates/compile_test.py`**: the harness from `wake-on-lan/test/compile_test.py` made generic: a
  `flow()` builder, a case table (flow, expected errors, expected warnings), the `THINGSTUDIO_COMPILE` setting, stdlib
  only. An agent copies it into `<set>/test/` and fills in the cases.
- **Every example is a test case:** each `<set>/<set>/examples/*.flow.json` must compile clean in the set's compile
  test, so the flows that users and LLMs copy are known to work. Check whether the current tests do this; if not,
  add it, and have `check-docs.py` or the template make it the rule.
- **Where flow structure comes from:** the shape of a `.flow.json` (node `type` strings such as `wol/wol`, `edges`,
  `configs`, `layout`) must be cited from the user guide, not copied from our tests. Where the guide doesn't say,
  that is a docs core request: an outside agent writing test flows hits this first.
- **AGENTS.md** (Part A, commands section) points here, and the bundle README template's "For flow authors and LLMs"
  section (B2) links to the set's example flows as known-good starting points.

## Order of work

1. A1 to A3 and A6 (root AGENTS.md checklists, commands, briefing template): one commit.
2. A4 and A5 (per-set AGENTS.md files, history moved out): one commit per set, each passing `check-docs.py`.
3. B1 (`make-llms-txt.py`, the intents source, `llms.txt`, the check): one commit, after Mike picks (a) or (b) and
   confirms how HA is handled.
4. B4: the testing guide and harness template, then every set's compile test covering its examples.
5. B2 for each set, then B3's status.
6. A7 and A8 review: read the result as a model with no tools would, and cut what doesn't help.

## Decisions for Mike

- Where the intent phrases live: (a) `docs/node-intents.json` or (b) a line in each bundle README.
- HA in `llms.txt`: one pointer to core, or full lines until the move is done.
- Name of the README section for LLMs.
- Whether `llms.txt` links use GitHub `blob` URLs or raw URLs.
- Whether the testing guide lives here (`docs/testing-custom-nodes.md`) or is proposed to core's user guide as a
  docs request, with Extras keeping only the harness. It's about custom nodes in general, so core's guide may be
  the better home.
