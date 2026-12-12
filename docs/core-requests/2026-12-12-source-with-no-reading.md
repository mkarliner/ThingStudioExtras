# What a source does when it has no reading

**Type: docs.** Status: merged as https://github.com/mkarliner/ThingStudio/pull/41 (2026-12-12). The change is drafted as
`2026-12-12-source-with-no-reading.patch` (against ThingStudio `main` @ 0b48e147, `docs/user-guide/` only).

## What we were trying to do

Write a distance-sensor source (an ST VL53L0X time-of-flight sensor) that reads once per `intervalMs`. Sometimes
there is nothing to report: nothing is in range (the sensor gives 8190 mm), or the reading failed this time and the
next one may work.

## What the user guide says

*Writing custom nodes*, "The behavior":

> Source — called once per `intervalMs`, must return a `msg`:

A transform may "return the (possibly modified) `msg`, or `None` to stop it propagating". Nothing says whether a
source may do the same, or what happens if `emit` raises. *Errors* covers load, compile and deploy time, but not a
source that fails one reading at run time.

## What happened

On 2026-12-12 we had Qwen4-35B-A3B (and Gemma-4-26B-A4B) write this node 24 times from the guide (15 and 9). Of the
13 Qwen nodes that gave readings, 10 sent 8190 downstream as a distance when nothing was in range. The example
flow lights an LED when the distance is under 100 mm, so a false reading like that is harmless here. With an
"over 1000 mm" rule it wouldn't be. Two raised an error on every tick instead, and one sent a `msg` with `None` as
its payload. None of them returned `None` from `emit`. All of them had read "must return a `msg`", and it decided
what they did.

## What ThingStudio does (checked in core at 0b48e147, with Mike's permission)

- **`None` from `emit` already skips the tick.** The generated poll loop runs the chain only `if msg is not None`
  and sleeps for `intervalMs` either way (`editor/src/compiler/compile.ts`, the poll-based source branch).
- **An exception from `emit` stops that chain until the next deploy.** The per-task boundary in
  `device-runtime/src/runtime.py` (`_guarded`) reports it as `[NODE_ERROR]` and the task ends; the rest of the flow
  keeps running. The function node page and *Debugging*, "Reading a node error", say this ("the chain stops");
  *Writing custom nodes* doesn't.

So a node that raises when nothing is in range stops reading for good on the first empty tick. That's worse than
sending 8190, and 2 of the 13 runs did it.

## What we need

Two changes to *Writing custom nodes* (the patch):

1. "The behavior", the source line:

   > Source — called once per `intervalMs`. Return a `msg` to send one, or `None` to send nothing this time
   > (a sensor with no valid reading, say); it is called again at the next interval:

2. *Errors*, a new **Run time** paragraph after **Deploy time**. It links to *Debugging*, "Reading a node error"
   (the one home for what a node error does, per the docs style guide) rather than restating it:

   > **Run time** — an exception from `run()` or `emit()` is a node error, and a node error stops your
   > node's chain. See [Reading a node error](debugging.md#reading-a-node-error). So don't raise for a reading
   > that can fail now and then: return `None` from `emit` to skip it, and raise only for a fault the user has
   > to fix, with a message that says what to do.
