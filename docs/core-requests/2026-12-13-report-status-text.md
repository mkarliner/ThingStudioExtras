# A reason beside a custom node's status dot

**Type: docs** (if `runtime.report_status` already takes a text) or **core** (if it doesn't).
Filed: not yet.

## What we were trying to do

Show why the `vl53l0x` node (the `vl53l0x` set) isn't reading, the way built-in sensor nodes do: *Debugging*, "I2C
device not answering", says "A sensor node's status dot shows **disconnected**, with "no reply at 0x76"".

## What the user guide says

- *Writing custom nodes*, "The descriptor", the `nodeId` kind: "Use it to report status about yourself:
  `runtime.report_status(properties['id'], 'connected')`." Nothing else on `report_status`: which statuses there are,
  or whether a reason can go with one.
- *Writing custom nodes*, "The flow's MQTT client": the client reports `connected`, `disconnected` or `error`.

## What happened

The compiled code of a flow with a bme280 (`thingstudio-compile --out`, v0.17.3) calls
`runtime.report_status(_node_id, state, text)`, with a third argument. The guide doesn't document one, so the
vl53l0x node calls `report_status(id, status)` and prints the reason to the console instead, once per change.

## What we need

The guide to list the statuses a custom node may report, and to document the reason text if `report_status` takes
one, with where the editor shows it.
