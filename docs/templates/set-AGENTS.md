# <Set>: rules for agents

Read the root `AGENTS.md` first: its rules hold here. This file adds only what is particular to this set.

<!-- Becomes <set>/AGENTS.md. Keep every heading, in this order; one that doesn't apply says so in a line ("None.").
Write current practice: history goes in docs/working-notes/. Keep it short, and link to the set's docs rather than
repeat them. No tool names from any one agent product: this file must make sense to any model. -->

## Status

<!-- One or two lines: tested how far, the ThingStudio pin, whether the set is open for work. Then where the latest
briefing is. -->

## Commands

<!-- From the repository root, with $WORK a work folder outside the repository. Every command the set's tests need,
in the order to run them, each checked by running it: setup.sh, compile_test.py, and any others. Then what a
first run needs (a checkout setup.sh asks for, a runtime it fetches) and which interpreters each test runs under. -->

## Interface spec

<!-- docs/SPEC.md and docs/vectors/, what they cover, and which test runs the vectors. Changes to the spec need
Mike's permission (root AGENTS.md, "Interface specs in this repo"). Or "None:" and where the contract lives. -->

## Tools

<!-- Each file in tools/: what it's for, what it needs (packages, pinned in a requirements file with hashes), what it
changes and whether it cleans up after itself. -->

## Secrets

<!-- What the set's tools read from the environment, and which of it comes from the root env.sh. Never the values. -->

## Hardware

<!-- The boards the set is tested on (with their --board ids), firmware, and what a board pass needs to know: power,
resets, anything not to do to the hardware. Where the board-pass runbook is. -->

## Rules for this set

<!-- Rules that hold only here, each with where it came from ("Mike, YYYY-MM-DD"). "None." if none. -->
