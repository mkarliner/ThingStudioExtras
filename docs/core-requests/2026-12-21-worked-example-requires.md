# The worked example's wake-on-lan `requires` doesn't follow the kinds table

**Type: docs.** Status: not filed yet.

## What we were trying to do

Write `requires` for Extras' wake-on-lan add-on from *Publishing add-ons*, and check it against the page's own worked
example, which lists wake-on-lan.

## What the user guide says

*Publishing add-ons*, "`requires`", the kinds table: `custom-nodes` needs "`node-descriptor` and `runtime-api`;
`node-compile-context` if any node has a `.compile.py`; `library-format` if any bundle has a `lib/`".

*Publishing add-ons*, "Worked example": the wake-on-lan entry, version 1.2.0, has

```json
"requires": {
  "node-descriptor": "2.0",
  "runtime-api": "1.0",
  "flow-file": "1.0"
}
```

## What happened

The wake-on-lan bundle has a compile hook and a library (`wol.compile.py`, `lib/wol_packet.py`), so by the table it
needs `node-compile-context` and `library-format` too. Our tool, following the table, gives at ThingStudio `main` @
d8b08089:

```json
"requires": {
  "flow-file": "1.0",
  "library-format": "1.0",
  "node-compile-context": "1.0",
  "node-descriptor": "2.0",
  "runtime-api": "1.0"
}
```

A reader who copies the example's wake-on-lan entry gets a `requires` that the table says is wrong. The vl53l0x entry
in the same example is right.

## What we need

The worked example's wake-on-lan `requires` with `node-compile-context` 1.0 and `library-format` 1.0 added, or the
example says its wake-on-lan is a made-up add-on without a compile hook or a library. The example's signature and
`sha256` would change with it.
