# Developing ThingStudioExtras

Start here if you're adding or changing a set of custom nodes, whether you're a person or an AI agent. Find your task
in the table and read what it names. The rules are in [`AGENTS.md`](AGENTS.md).

This page only says where things are. If something moves, change it here.

## What to read

ThingStudio's own documentation is the published user guide. Don't read ThingStudio's code: if the guide doesn't say,
write a [core request](docs/core-requests/README.md).

| To do this | Read first |
|---|---|
| Make a new node | the guide's [Writing custom nodes](https://docs.thingstudio.net/custom-nodes/) and [Node conventions](https://docs.thingstudio.net/node-conventions/), then the nearest worked example below |
| Lay out and document a new set | [`docs/templates/`](docs/templates/README.md), and "Layout" and "Documentation" in [`AGENTS.md`](AGENTS.md) |
| Change an existing set | the set's `README.md` and `AGENTS.md`, then its `docs/how-it-works.md` |
| Test a set | [Testing custom nodes](docs/testing-custom-nodes.md), then the commands in the set's `AGENTS.md` |
| Find a built-in node | "Node reference" in [ThingStudio's llms.txt](https://docs.thingstudio.net/llms.txt) |
| Find a node in this repository | [`llms.txt`](llms.txt) |
| Publish a set as an add-on | the guide's [Publishing add-ons](https://docs.thingstudio.net/publishing-add-ons/), then "Package index" in [`AGENTS.md`](AGENTS.md) |
| Add a third-party library | "Third-party code" in [`AGENTS.md`](AGENTS.md), and [`THIRD-PARTY.md`](THIRD-PARTY.md) |

## Worked examples

| Your node | Example |
|---|---|
| Your first one, or one that uses the network | [wake-on-lan](wake-on-lan/docs/how-it-works.md) |
| Reads an I2C sensor, or ports a driver | [vl53l0x](vl53l0x/docs/how-it-works.md) |
| Talks to a device over a UART | [ld2410c](ld2410c/docs/how-it-works.md) |
| Needs special firmware | [esp32-cam](esp32-cam/docs/how-it-works.md) |
| Several nodes that share a library, or MQTT | [home-assistant](home-assistant/docs/how-it-works.md) |

## What not to start from

`working-notes/`, here and in each set's `docs/`, is planning and history. Some of it is out of date.
