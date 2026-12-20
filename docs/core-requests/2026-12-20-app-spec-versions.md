# A user can't see which spec versions their ThingStudio App has

**Type: core** (the App shows them), with a **docs** part (the guide says where). Status: not filed yet.

## What we were trying to do

Tell the users of an Extras set what it needs. A set depends on the specs it carries, not on a ThingStudio release,
so each set's README now gives its `requires` (for example `node-descriptor` 2.0, `runtime-api` 1.0,
`node-compile-context` 1.0, `library-format` 1.0, `flow-file` 1.0) in place of "ThingStudio v0.17.3 or later". Until
the App installs add-ons, a user installs a set by copying its bundle into `~/.thingstudio/custom-nodes/`, and has to
check those versions against their App by hand.

## What the user guide says

- *Publishing add-ons*, "`requires`": "An add-on depends on the formats it carries, not on a ThingStudio release",
  and an App can use a version when its spec versions match by the rule given there.
- *Check a flow without the editor*, "Options": "`--spec-versions` prints the interface spec versions this build
  implements, the ones an add-on's `requires` is checked against."
- *Debugging*: "The editor's version is next to its name in the toolbar, and in **Help → About ThingStudio**."

Nothing says how a user of the App sees its spec versions, and nothing maps a release to the spec versions it has.
`thingstudio-compile` comes with a build from source; *Check a flow without the editor* doesn't say an installed App
has it (see also `2026-11-26-compile-cli-for-installed-users.md`).

## What happened

At ThingStudio `main` @ d8b08089 (2026-12-18), from a build from source:

```
node editor/dist-cli/thingstudio-compile.mjs --spec-versions
package-index         1.0
node-descriptor       2.0
node-compile-context  1.0
library-format        1.0
board-descriptor      1.0
runtime-api           1.0
flow-file             1.0
```

An App user has no equivalent, so a README that lists specs gives them nothing to check, and one that lists a release
contradicts the guide's model.

## What we need

- The App shows the spec versions it implements, where a user looks for its version: **Help → About ThingStudio**,
  as `--spec-versions` prints them.
- The guide says where (*Debugging*, beside the editor's version), and the release notes give each release's spec
  versions when one changes.
