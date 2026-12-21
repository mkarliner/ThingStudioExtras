# thingstudio-compile loads the old Home Assistant bundle that the guide says the App refuses

**Type: core**, or **docs** if the guide is out of date. Status: not filed yet.

## What we were trying to do

Re-run Extras' frozen home-assistant set's tests at ThingStudio `main` @ d8b08089 (2026-12-18, after v0.17.3). Its
README says not to install it on v0.16.0 or later, from what the guide says below; we expected the check command to
say so too.

## What the user guide says

- *Home Assistant*, "Upgrading from the custom-node bundle": "Delete the folder
  `~/.thingstudio/custom-nodes/home-assistant/`, or the bundle is skipped with a console line naming `ts_ha`."
- *FAQ*, "Why is my Home Assistant node or `ts_ha` refused as a built-in name?": a folder from the old custom-node
  bundle is still in `custom-nodes/`.
- *Check a flow without the editor*: the command checks a flow as the editor would, with `--custom-nodes` loading
  custom node packages.

## What happened

With the old bundle copied into a scratch `custom-nodes/` folder, the way a user installs it:

```
node editor/dist-cli/thingstudio-compile.mjs --custom-nodes cn home-assistant/home-assistant/examples/freenove-s3-ha.flow.json
OK  home-assistant/home-assistant/examples/freenove-s3-ha.flow.json: 17 nodes, 11 wires, 2 configs, 16798 bytes of MicroPython, 1 warning
  ...
  note: 7 custom node packages loaded from .../custom-nodes.
```

No line naming `ts_ha`, nothing refused or skipped; the set's 33 compile cases pass. Not checked in the App.

## What we need

One of:

- the check command refuses or skips the bundle the way the App does, with the same message, so a flow that passes
  the check doesn't then fail in the App; or
- if nothing refuses it any more, *Home Assistant* and the *FAQ* say so (and what happens when the bundle's
  `ha/*` types and the built-in `thingstudio/ha_*` types are both present).
