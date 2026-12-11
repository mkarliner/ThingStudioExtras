# Home Assistant: rules for agents

Read the root `AGENTS.md` first: its rules hold here. This file adds only what is particular to this set.

## Status

**Frozen since 2026-11-29:** Home Assistant is moving into ThingStudio core as built-in nodes, and this set isn't
developed further. Change it only when Mike asks. Compile-, vector- and MQTT-tested; the hardware pass is partly done.
Pinned to ThingStudio v0.14.0 (416f886f). Latest briefing: `docs/working-notes/continuation-briefing.md`.

## Commands

From the repository root, with `$WORK` a work folder outside the repository:

```
bash home-assistant/test/setup.sh $WORK
python3 home-assistant/tools/build-hooks.py --check
THINGSTUDIO_COMPILE=$WORK/ts/editor/dist-cli/thingstudio-compile.mjs python3 -B home-assistant/test/compile_test.py
MICROPYPATH=home-assistant/test/doubles:home-assistant/home-assistant/lib:$WORK/mp/extmod $WORK/mp/ports/unix/build-standard/micropython home-assistant/test/vectors_test.py home-assistant/docs/vectors
MICROPYPATH=home-assistant/test/doubles:home-assistant/home-assistant/lib:$WORK/mp/extmod $WORK/mp/ports/unix/build-standard/micropython home-assistant/test/mqtt_test.py home-assistant/home-assistant
```

- `setup.sh` fetches ThingStudio and MicroPython at their pinned commits, and builds ThingStudio with CPython 3.12.16
  from the installed `uv`. It hides `uv`'s output: if it stops with nothing printed after the ThingStudio line, `uv`
  couldn't supply 3.12.16 (2026-12-11, uv 0.11.32 had no download for it).
- `vectors_test.py` and `mqtt_test.py` also run under CPython: `python3 -B`, with `PYTHONPATH` in place of
  `MICROPYPATH`.
- `test/README.md` says what each test covers and what it doesn't.

## Interface spec

`docs/SPEC.md` (v1.2, frozen: changes need Mike's permission) is the contract with Home Assistant: topics, discovery
and value payloads. `docs/vectors/` checks `lib/ts_ha.py` against it through `vectors_test.py`; run it with any
change to `ts_ha`.

## Tools

- `tools/build-hooks.py`: the bundle's `*.compile.py` hooks are generated from `hooks/`; never edit them by hand.
  After editing `hooks/`, or a `ts_ha` definition a hook includes (`BUNDLE_VERSION`, `COMMANDABLE`,
  `build_discovery`), run it and commit the regenerated hooks with the change. `--check` writes nothing and fails on
  a stale hook.
- `tools/ha-probe.py`: publishes the SPEC's messages for a fake board (`ts-test-probe`) and reads back, through Home
  Assistant's REST API, what Home Assistant made of them. Clears every retained message it set, also on Ctrl-C.
- `tools/ha-cleanup.py`: removes test devices (named `ts-test…`) from Home Assistant by clearing their retained
  messages. Lists what it found and stops unless given `--yes`.

The probe and clean-up tools need paho-mqtt, pinned with its hash in `tools/requirements.txt`:
`pip install --require-hashes --only-binary :all: --no-deps -r home-assistant/tools/requirements.txt`, into a
virtual environment.

## Secrets

The probe and clean-up tools read `HA_URL`, `HA_TOKEN`, `MQTT_HOST`, `MQTT_PORT`, `MQTT_USER` and `MQTT_PASSWORD`
from the environment. Mike's values are in the root `env.sh` (root `AGENTS.md`, "Secrets").

## Hardware

- **Boards:** the kitchen-sink C3 (`board:kitchen-sink-c3`, example `kitchen-sink-ha.flow.json`) and the Freenove
  ESP32-S3 (`freenove-s3-ha.flow.json`); `starter-ha.flow.json` runs on any WiFi board.
- The C3 needs a power cycle between deploys (memory). Mike accepts this.
- Test boards are named `ts-test…` in Home Assistant, so `ha-cleanup.py` finds them afterwards.
- The hardware-pass checklist is plan task 1.9, in `docs/working-notes/continuation-briefing.md` ("Next, in order").

## Rules for this set

- `docs/working-notes/phase-0-briefing.md` and Phase 0 of `implementation-plan.md` record core-side work from before
  the root rule "We are a ThingStudio user", and name core files. They are history, not a source on core.
