# What `type` a flow file gives a custom node

**Type: docs.** Status: written 2026-12-11, not filed. The change is drafted as
`2026-12-11-custom-node-type-in-flow-file.patch` (against ThingStudio `main` @ 7c2f5dd9, `docs/user-guide/` only):
`git am` it on a branch of ThingStudio and open the pull request.

## What we were trying to do

Write test flows for our custom nodes as an outside author would: from the user guide alone, without the editor
(`docs/testing-custom-nodes.md`, level 1).

## What the user guide says

- *Writing flows with an AI assistant*, "The flow file": a node is `{ "id", "type", "properties" }`, and `type` is
  `thingstudio/<kind>`. That covers the built-in nodes.
- *Writing flows with an AI assistant*, "Custom nodes": a custom node is a `<name>.node.json` and `<name>.node.py` in
  `~/.thingstudio/custom-nodes/`, and the check loads that folder. Nothing about the `type` a flow uses for one.
- *Writing custom nodes*, "The descriptor" and "Descriptor rules in one place": the descriptor's `type` is
  `namespace/name` (for example `custom/doubler`). Nothing says this is also the string a flow file holds.

## What happened

Using the descriptor's `type` as is works: our flows give the Wake-on-LAN node `"type": "wol/wol"` and
`thingstudio-compile` (ThingStudio v0.14.0, 416f886f, and `main` @ 69ab5bd3) compiles them. But an author reading the
guide has to guess it, and the built-in pattern points the wrong way. Checked 2026-12-11 with v0.14.0:

```
node dist-cli/thingstudio-compile.mjs --board board:kitchen-sink-c3 --custom-nodes wake-on-lan t.flow.json
  "type": "thingstudio/wol"  ->  error: node wake: unknown node type "thingstudio/wol"
  "type": "wol"              ->  error: node wake: no custom node package defines type "wol" -- its .node.json and .node.py go in wake-on-lan
  "type": "wol/wol"          ->  OK
```

An AI assistant writing a flow meets this first.

## What we need

One sentence in *Writing flows with an AI assistant*, "The flow file" (and the same in "Custom nodes", and in
*Writing custom nodes*' description of `type`), proposed text:

> For a custom node, `type` is the `type` in its descriptor, exactly as written there (for example `custom/doubler`),
> not `thingstudio/<kind>`.
