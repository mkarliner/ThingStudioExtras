# A user-guide page on testing custom nodes

**Type: docs.** Status: written 2026-12-11, not filed. The change is drafted as
`2026-12-11-testing-custom-nodes-guide.patch` (against ThingStudio `main` @ 7c2f5dd9, `docs/user-guide/` only):
`git am` it on a branch of ThingStudio and open the pull request. The page also needs adding to the site's
navigation under "Extending and automating"; that file is outside `docs/user-guide/`, so the patch leaves it out. Mike, 2026-12-11: keep the guide in Extras and propose it
for core's user guide too.

## What we were trying to do

Show that a set of custom nodes works, and explain how to someone writing their own: an author, or an AI assistant
that has just written a node and needs to prove it.

## What the user guide says

- *Writing custom nodes* has no section on testing: nothing on test flows, checking a node's errors, testing its
  library off the board, or a board pass.
- *Check a flow without the editor*, "What it doesn't check", says the custom node's Python is checked for syntax only,
  and to test its body on its own with sample messages. It doesn't say how.
- *Writing flows with an AI assistant*, "The loop", has an assistant check each flow with `thingstudio-compile`, but
  nothing on checking the custom nodes in it beyond their loading.

## What happened

Our three node sets each grew the same three kinds of test without a guide to follow: compile cases run through
`thingstudio-compile` with the bundle installed as a user installs it, the bundle's library tested against written-down
cases under MicroPython's unix port, and a self-checking flow on a board. We've written that up as
`docs/testing-custom-nodes.md`, using only what the user guide documents, with a copyable harness,
`docs/templates/compile_test.py`.

## What we need

A page in the user guide, under "Extending and automating" beside *Writing custom nodes*, titled *Testing custom
nodes*. Proposed text: `docs/testing-custom-nodes.md` in ThingStudioExtras, without its last section ("In
ThingStudioExtras"), and with "A harness to copy" pointing to wherever core would keep the harness (or to
ThingStudioExtras'). Two things it currently has to work around would change with it:

- An installed App doesn't include `thingstudio-compile` (#22, open); the page tells authors to build it from source.
- The `type` a flow file gives a custom node isn't stated (`2026-12-11-custom-node-type-in-flow-file.md`).
