# Project rules for ThingStudioExtras

ThingStudioExtras holds optional add-ons for ThingStudio: sets of custom nodes (the root `README.md` indexes them),
with their libraries, tools and tests. Nothing here ships with ThingStudio; a user installs a bundle by copying its
folder into `~/.thingstudio/custom-nodes/`.

## Start of a session

`DEVELOPERS.md` says what to read for each task.

1. Read the set's `README.md` and `AGENTS.md`, then its latest briefing in `<set>/docs/working-notes/`: the newest
   `briefing-YYYY-MM-DD.md`, or, before those, the briefing with the latest date in its first line. For work across
   the repo, the latest briefing in `working-notes/`.
2. Look for another session's uncommitted work before you edit: `git status`, `git diff --stat`, and `date` against
   the times in `ls -lt` of the folders you'll touch. Leave that work alone and say so.
3. Build the set's pinned ThingStudio (and MicroPython, where its tests use it) with its `test/setup.sh`, in a work
   folder of your own outside this repository. See Commands.

## Before you finish

Each step's rule is in the section named.

1. `python3 docs/check-docs.py` passes (Documentation), with the docs changed in the same commit as the behaviour.
2. The set's tests pass, its SPEC vectors included when you touched anything the SPEC defines (Commands, Interface
   specs).
3. A briefing for the next session, from `docs/templates/briefing.md`, as
   `<set>/docs/working-notes/briefing-YYYY-MM-DD.md` (or `working-notes/` for repo-wide work). Update today's if
   it exists; leave older briefings as they are.
4. The briefing names every toolchain used and everything fetched, with versions, including what failed
   (Third-party code).
5. Don't commit unless Mike asks: give him the `git add` and `git commit` commands, with the message.

## Commands

From the repository root. Each set pins its own ThingStudio build, and the pins differ, so give each set its own
work folder (`$WORK` below) outside the repository. `setup.sh` refuses a folder inside it.

```
python3 docs/check-docs.py
bash <set>/test/setup.sh $WORK
THINGSTUDIO_COMPILE=<ts>/editor/dist-cli/thingstudio-compile.mjs python3 -B <set>/test/compile_test.py
node <ts>/editor/dist-cli/thingstudio-compile.mjs --describe <kind>
```

- `setup.sh`: fetches and builds the set's pinned ThingStudio, and MicroPython's unix port where the set's tests use
  it, and fails if a checkout isn't at its pin. A build takes a few minutes.
- `compile_test.py`: runs the set's flows through `thingstudio-compile` with the bundle installed the way a user
  installs it, and checks the errors and warnings each should give (user guide, "Check a flow without the editor").
- `docs/testing-custom-nodes.md`: how these tests are built and how to write them for a new set, with the harness
  `docs/templates/compile_test.py`. Every example flow is a compile case: `check-docs.py` fails if a set's
  `compile_test.py` doesn't name one.
- `--describe <kind>`: a built-in node's ports, properties and defaults. It doesn't describe custom nodes, ours
  included (`docs/core-requests/2026-11-26-describe-custom-nodes.md`).

`<ts>` is the ThingStudio checkout `setup.sh` builds in `$WORK`. Each set's `AGENTS.md` gives its own commands: where
the builds go, what a first run needs, and the set's other tests (library vectors, MQTT).

## Layout: one folder per node set

Each set of related nodes has its own top-level folder, and a session normally works inside one of them. Read the
working notes of the set you're working on, not the others.

```
<set>/
  README.md              the set's landing page (repo view): what it is, status, where everything is
  AGENTS.md              the set's own rules for agents: commands, spec, tools, secrets, hardware
  THINGSTUDIO_VERSION    the build the set is developed and tested against
  <set>/                 the bundle: exactly what the user copies into ~/.thingstudio/custom-nodes/
    README.md            user docs; docs/<node>.md per node when the set is too big for one page
    examples/
  docs/
    how-it-works.md      the worked example for node authors
    SPEC.md  vectors/    the set's interface contract, when it has one
    working-notes/       scoping, plan, briefings (briefing-YYYY-MM-DD.md): history, not docs
  tools/  hooks/  test/  development-only, never copied
```

Repo-wide: `README.md` (what Extras is, and the index of sets), `LICENSE` (Apache 2.0), `AGENTS.md`, `CLAUDE.md`, `THIRD-PARTY.md` (the
third-party ledger), `docs/core-requests/` (requests from any set), `docs/templates/` (skeletons for a set's docs and
briefings), `working-notes/` (briefs and briefings for repo-wide work), `docs/check-docs.py` (the documentation
check), `tools/package-index.py` (each set's `package.json`, and the add-on zips and `index.json` of the package
index; see Package index), and `llms.txt` (the index for language models). `CLAUDE.md` adds rules for one agent's sandbox only.

## Package index

Sets are published as ThingStudio add-ons (user guide, *Publishing add-ons*): a zip per set version, `index.json`
(index id `thingstudio-extras`) and its signature. A set in the index has `<set>/package.json`: `name`, `summary`,
`docs` and `version` by hand; `requires`, `contains` and `hasCode` computed. A set depends on the specs it carries,
not on a ThingStudio release (Mike, 2026-12-18): `requires` comes from `--spec-versions` of the set's pinned build.

```
python3 tools/package-index.py package-json <set> --compile <ts>/editor/dist-cli/thingstudio-compile.mjs [--check]
python3 tools/package-index.py build --out <dir> --url <template> --compile <set>=<mjs> ... [--previous <index.json>]
python3 tools/package-index.py check <dir>
```

- Rerun `package-json` when a set's files or pin change, and raise its `version` when anything in its zip changes.
- Hosting (Mike, 2026-12-21): the zips, `index.json` and `index.json.sig` are together on GitHub Pages, from the
  `gh-pages` branch, so `--url https://mkarliner.github.io/ThingStudioExtras/{id}-{version}.zip`. One push publishes
  them. There are no GitHub releases. Never change or delete a zip the index lists: raise the version instead.
- `build` runs from a clean checkout into a folder outside the repo, and never signs. Signing is Mike's, on his
  machine, after the tests (guide, "Signing"). The zip moves a bundle's `examples/` to the zip's top level; the bundle
  keeps them, so copying it into `custom-nodes/` still works.

## We are a ThingStudio user, not a ThingStudio developer (Mike, 2026-11-25)

This repo exists partly to dogfood ThingStudio. Work here as an outside custom-node author would, with what an
outside author has:

- **Read only the user documentation.** The user guide as published at https://docs.thingstudio.net/, or the copy
  that ships with the installed ThingStudio (the editor serves it at `/docs`). Its source, `docs/user-guide/` in
  `mkarliner/ThingStudio`, counts as the same thing. Nothing else from the core repo: not the code, the tests and
  their fixtures (pymock), `interfaces/`, the design doc, `docs/working-notes/`, or core's project docs and
  briefings.
- **Use only a ThingStudio built or installed the way the user guide says:** a release, or the guide's "From
  source" build at a pinned commit, which is what each set's `test/setup.sh` makes, in a work folder outside this
  repo. That checkout is for building `thingstudio-compile` and the editor, not for reading. Never a path from this
  repo into a core checkout.
- **When the docs don't say, that is a finding.** Don't guess from memory of the core code and don't go and read it.
  Write down the question as a user would ask it, then either carry on with what the docs do say or stop and raise
  a core request.
- **Core changes go through a request, never a direct edit.** See below.

**Finding a node.** Don't read the whole guide. Start at the "Node reference" section of
https://docs.thingstudio.net/llms.txt: one line per built-in node, grouped (General, Network, Hardware and so on),
each linking to that node's page. Open only the pages you need. Take exact property names, defaults and ports from
the node catalog (https://docs.thingstudio.net/nodes-catalog/) or `thingstudio-compile --describe <kind>`, never
from memory. If the hardware the task names isn't on the list, check the custom nodes already in this repo and in
`~/.thingstudio/custom-nodes/`, then ask, or write a custom node; never invent a built-in node. This repo's own nodes
are in its `llms.txt`, with exact properties in each bundle README's "For flow authors and LLMs" section.

The test for any doubt: could someone who has only installed ThingStudio and read its docs do this? If not, it is
either a core request or not something to do here.

## Core requests

When a bundle needs something core doesn't offer, or the docs are missing, wrong or unclear:

1. Write the request in `docs/core-requests/YYYY-MM-DD-<slug>.md`: what we were trying to do, what the user guide
   says (page and section), what happened (exact command and output), and what we need. Write it from the user's
   side: describe the behaviour wanted, not an implementation in core files you haven't seen.
2. Mark it **docs** (the guide is missing or wrong; a pull request against `docs/user-guide/` only, with the proposed
   text) or **core** (behaviour; an issue on `mkarliner/ThingStudio`).
3. Mike files it, or the session does if it has GitHub access to ThingStudio for that. Add the PR or issue link to
   the file. The work itself happens in the ThingStudio project, not here.
4. Until it lands, the bundle works within what's documented, or the task waits. No workarounds that lean on
   undocumented behaviour.

## Interface specs in this repo

Each bundle's contract with the outside world has a spec, e.g. `home-assistant/docs/SPEC.md` with
`vectors/`. Read it before changing anything it defines, run its vectors in the same change, and change the spec
itself only with Mike's permission in the session.

## Documentation (Mike, 2026-11-27)

Each set is documented so it stands alone, and so it can serve as a model for someone writing their own custom nodes.
A set writes for three readers, in three places:

| Reader | Needs | Where |
|---|---|---|
| **User:** installs the nodes and uses them | install, the specs it needs (its `package.json`), what each node does, a working example, every failure and what to do about it, limits | the bundle: `<set>/<set>/README.md`, plus `<set>/<set>/docs/<node>.md` per node in a bigger set |
| **Author:** building their own nodes, using this set as the example | how the set is built and why: each file's job, the user-guide sections it relies on, design decisions, how it's tested | `<set>/docs/how-it-works.md` |
| **Maintainer or agent** | the set's commands, tools and hardware; scoping, plan, briefings | `<set>/AGENTS.md`; `<set>/docs/working-notes/`: history, and may be stale |

`<set>/README.md` is the landing page for someone browsing the repo: two or three sentences, status, the specs
it needs, and links to the three above. The skeletons are in `docs/templates/`; keep their headings so that sets
can be compared side by side.

Rules:

- **Standalone.** A set's docs don't need another set or the repo docs to make sense. The bundle's docs must still work
  once the folder is copied into `custom-nodes/`: link to https://docs.thingstudio.net/ and upstream docs, never with
  a relative path out of the bundle.
- **Every node is documented.** The descriptor has a `description` and a `help` on every property except a
  `configRef` (user guide, *Writing custom nodes*, "The descriptor"); the user docs name each node and give its
  inputs, outputs, properties and every failure message. The editor shows the first two; the docs carry what doesn't
  fit in a tooltip.
- **Cite the user guide by page and section**, as published. `how-it-works.md` explains only what an author with the
  guide could do; anything that needed more is a core request, not an explanation.
- **Docs change in the same commit as the behaviour,** including the "Needs" line and the root `README.md`
  index when a set is added or its status changes.
- **Two docs are generated from the descriptors; never edit them by hand.** `llms.txt`, by `docs/make-llms-txt.py`,
  with the intent phrases in `docs/node-intents.json`; and the node reference in each bundle README's "For flow
  authors and LLMs" section, by `docs/make-flow-blocks.py`. A new node or a changed descriptor reruns both, in the
  same commit.
- **Check:** `python3 docs/check-docs.py` from the repository root; it also fails when a generated doc is stale. Its
  KNOWN GAP entries are reported without failing, and fail once fixed, so they get removed.

## Engineering rules carried over from ThingStudio

The user guide states the ones a node author meets. These also apply here:

- **Don't block.** The most common custom-node mistake, so it's called out here: one event loop runs every node on
  the board, so no `time.sleep()`, and no wait on a device without a limit. Wait with `await asyncio.sleep_ms()`; a
  quick bus read is fine only if it can't hang. A driver ported from a plain MicroPython script usually breaks this.
  User guide, *Writing custom nodes*, "Don't block" (https://docs.thingstudio.net/custom-nodes/#dont-block; in the
  published guide from 2026-12-10, not yet in the copy shipped with ThingStudio 0.17.1 or earlier).
- **Fault handling over the happy path.** One deterministic path, each step a named state with one clear failure.
  No recovery chains. Every failure message says what happened, the figure that names it, and what the user can do.
- **No trivial implementation that won't scale.** Prefer the comprehensive design, or leave the feature out.
- **The name is ThingStudio** (capital S) in docs and UI text.
- Don't use the phrase "load bearing".

## Build vs external software

When considering any non-trivial additions to the codebase, do a technology selection exercise.
This identifies if there is existing software outside our repos that may be used for part or all of the functionality
or if we should build part or all of the functionality in house.
Use a reasonable amount of effort, ie the amount of due diligence that a human would do in 10 to 15 minutes using
Google or other search or tools Mike provides.
Say what you found, what you recommend and why. Wait for Mike's answer before building.

The factors for selection of external software are:
- is it actively maintained, or actively used and stable?
- how easy is it to build ourselves?
- the license, it should be permissive open source
- is it proven on real hardware?
- does it fit: does it do what we need, without blocking calls, on the boards we support?
- its size: flash and RAM on the board, or what it adds to the editor
- what else it pulls in (dependencies)
- how much we'd have to change it. If it's a lot, it's ours to maintain anyway
- can we trust it? The third-party rules apply

## Third-party code: pinned, scriptless, gated (Mike, 2026-11-26; aligned with ThingStudio's rules 2026-11-27)

Anything fetched from outside this repository (Python and npm packages, the ThingStudio and MicroPython builds the
tests use, toolchains) is code that runs on Mike's machine or his boards. It is untrusted until it is all three:

- **Pinned** to an immutable identifier: a full commit hash, an exact version with its hash, a lockfile. A tag or a
  branch name can move, so it isn't a pin on its own.
- **Installed without its own code running:** `npm ci --ignore-scripts`; pip with `--only-binary :all:` (wheels,
  no build scripts).
- **Checked by something that fails, not warns, when it changes:** pip `--require-hashes`, `npm ci` against the
  committed lockfile, a commit check like `home-assistant/test/setup.sh`'s.

And:

- **Warn Mike before adding or installing a package:** name it and say why. Prefer fewer dependencies and
  sanity-check a new one (maintenance, install scripts). A bundle's board code uses MicroPython and what the user
  guide documents, nothing else.
- **npm:** `npm ci`, never a bare `npm install` once a lockfile exists, and commit the lockfile. No git-URL
  dependencies. No bulk upgrades (`npm update`, `ncu -u`): review each. Never an arbitrary `npx <package>`; `npx --no`
  for one that isn't already a dependency.
- **Prefer a tool that's already installed** (such as `uv`) to fetching one.
- **Install instructions never give `curl | sh` alone:** a plain download (a releases page) alongside, as an equal
  choice, and how to read the script first.
- **Ledger:** every third-party dependency of a bundle, tool or test gets a line in `THIRD-PARTY.md` in the same
  change, with version and licence from the package's own metadata.
- **Briefings** name every toolchain the session used and what was fetched, from where, at which version, including
  commands that didn't work.
- **Never install or build inside this repository or in `~/.thingstudio/`:** use a work folder of your own.

## Secrets

`env.sh`, at the repository root, holds Mike's credentials for the sets' tools; each set's `AGENTS.md` says which its
tools read. It is git-ignored and must stay out of commits, docs, briefings and chat. Tools read credentials from the
environment only.
