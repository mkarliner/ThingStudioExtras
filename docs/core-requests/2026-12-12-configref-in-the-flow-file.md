# What a custom node's `configRef` holds in a flow file

**Type: docs.** Status: merged as https://github.com/mkarliner/ThingStudio/pull/42 (2026-12-12). The change is drafted as
`2026-12-12-configref-in-the-flow-file.patch` (against ThingStudio `main` @ 0b48e147, `docs/user-guide/` only).

## What we were trying to do

Write a custom I2C sensor node that joins the flow's I2C bus, and an example flow file that uses it, from the guide.

## What the user guide says

- *Writing custom nodes*, "Sharing a config (I2C bus, touch panel)": "A `configRef` property lets your node pick one
  of the flow's config nodes. Its value in `properties` is that config's own properties as a dict".
- `thingstudio-compile --describe thingstudio/bme280` (and the node catalog): the built-in I2C nodes have an
  `i2cConfigId` property, "the id of a `thingstudio/config/i2c-bus` config", a string.

So at run time a custom node gets a dict, and in a flow file a built-in gets a string id. The guide never says what a
custom node's `configRef` holds in the flow file.

## What happened

On 2026-12-12, one of three runs of Qwen4-35B-A3B given only the published docs went into the bundled
`thingstudio-compile.mjs` 13 times (`i2cConfigId`, `config/i2c-bus`, `referencedConfigs`) to settle it. The answer
it found, and what every working run's example does: the flow file holds the config's `id`, as for a built-in. The
node gets the properties dict.

```json
"properties": { "bus": "cfg-i2c", "address": 41, "intervalMs": 100 }
"configs": [{ "id": "cfg-i2c", "type": "thingstudio/config/i2c-bus", "properties": { "bus": 0, "sda": 4, "scl": 5, "freq": 100000 } }]
```

## What we need

One sentence in "Sharing a config", after the dict sentence. Proposed text (the patch):

> In a flow file the property holds the config's `id`, the same as a built-in node's `i2cConfigId`; ThingStudio
> hands your code that config's properties instead.
