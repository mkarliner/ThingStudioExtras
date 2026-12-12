# Compile-check cases for ThingStudio issue #40

**core**, for https://github.com/mkarliner/ThingStudio/issues/40 (compile-time warnings for the commonest
custom-node mistakes). Results at v0.17.3:
https://github.com/mkarliner/ThingStudio/issues/40#issuecomment-7654580458

The mistakes that the 2026-12-12 testing session saw small models make, as test cases. Each case is the good node in
`good/` with one mistake planted in it, compiled with `thingstudio-compile` and the node's flow, and compared with what
issue #40 asks for: a warning, an error, or (for the controls) a clean pass. When core has the checks, every case
should be met.

## Run

From the repository root, with a `thingstudio-compile.mjs` built the way the user guide says (*Check a flow without
the editor*: a checkout at a pinned commit, `npm run build:cli`), in a work folder outside this repository:

```
THINGSTUDIO_COMPILE=<ts>/editor/dist-cli/thingstudio-compile.mjs python3 -B docs/core-requests/2026-12-12-compile-checks-cases/run_cases.py
```

`--work DIR` puts the copies there (default: a new temporary folder; never inside this repository). `--markdown`
prints the table as Markdown, for an issue comment. Exit status 0 when every case is met.

## Files

- `good/tofdemo/`: a bundle with one source node, `tofdemo/tof`, a stand-in I2C distance sensor, and a library
  `lib/tofhelp.py`. It keeps every rule the cases break: a `runtime.shared` bus, `await` between polls, a limit on the
  wait, `None` for no reading, `topic` set. It isn't a working VL53L0X driver; the cases only compile it.
- `good/tof-test.flow.json`: the node wired to a `debug` node.
- `run_cases.py`: the cases. Each is tagged with its item number in issue #40.

## Cases

19 planted mistakes, one or more for each of items 1-10 and 12 in issue #40, and three controls:

- a syntax error in the `.node.py`, which core already catches. Item 11 asks for that error to name the node's file
  and line, not `/in.py`; the case counts any error as met, so check the message by eye.
- a `time.sleep_ms` at module level (setup, run once at deploy). It must stay clean: ThingStudio's own example nodes
  (`lsm6ds3`, `rm68090`) sleep in setup, so a blocking-sleep check should look only inside `run()`/`emit()`/`wait()`
  and what they call.
- the good node unchanged.

A wanted warning is also met by an error; a wanted error is not met by a warning.

## Results

| Build | Met |
|---|---|
| v0.17.3 (a09d3432), 2026-12-12 | 3 of 22: the controls only. Every planted mistake compiles with 0 warnings. |
