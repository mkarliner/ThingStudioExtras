"""Compile-check cases for ThingStudio issue #40 (compile-time warnings for custom-node mistakes).

Copies the good node in good/ once per case into a work folder outside this repository, plants one mistake in
each copy, compiles it with thingstudio-compile, and compares the result with what issue #40 asks for.

    THINGSTUDIO_COMPILE=<ts>/editor/dist-cli/thingstudio-compile.mjs python3 -B run_cases.py [--work DIR] [--markdown]

--work defaults to a new temporary folder. Exit status 0 when every case gives the result it should, 1 otherwise,
so a build that has the checks should exit 0. At v0.17.3 every planted case passes with 0 warnings (gaps).
"""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
GOOD = HERE / 'good'
BOARD = 'board:kitchen-sink-c3'
FLOW = 'tof-test.flow.json'

E = "async def emit(properties):\n"


def in_emit(line):
    return lambda s: s.replace(E, E + "    " + line + "\n", 1)


def at_top(line):
    return lambda s: line + "\n" + s


def setup_sleep(s):
    return s.replace("_addr = 0x29\n", "_addr = 0x29\nimport time\ntime.sleep_ms(50)\n", 1)


# (name, issue #40 item, file the mistake goes in, edit, wanted: "clean" / "warning" / "error")
CASES = [
    ("time.sleep(0.05) in emit()", "1", "py", lambda s: at_top("import time")(in_emit("time.sleep(0.05)")(s)), "warning"),
    ("utime.sleep_ms(50) in emit()", "1", "py", lambda s: at_top("import utime")(in_emit("utime.sleep_ms(50)")(s)), "warning"),
    ("time.sleep_ms in a lib/ function", "1", "lib",
     lambda s: "import time\n" + s.replace("    return", "    time.sleep_ms(30)\n    return"), "warning"),
    ("while not ready(): pass in emit()", "2", "py",
     in_emit("while not (_i2c.readfrom_mem(_addr, 0x13, 1)[0] & 0x07): pass"), "warning"),
    ("own machine.I2C in setup, not runtime.shared", "3", "py",
     lambda s: s.replace("runtime.shared('i2c', _bus, (_scl, _sda, 400000),\n                      lambda: machine.I2C",
                         "(lambda: machine.I2C").replace("freq=400000))", "freq=400000))()"), "warning"),
    ("new machine.I2C on every reading", "3", "py",
     in_emit("_i2c = machine.I2C(0, scl=machine.Pin(5), sda=machine.Pin(4))"), "warning"),
    ("import ts_ha (another bundle's library)", "4", "py", at_top("import ts_ha"), "warning"),
    ("import ts (no such module)", "4", "py", at_top("import ts"), "warning"),
    ("source with run(), no emit()", "5", "py",
     lambda s: s.replace("async def emit(properties):", "async def run(msg, properties):"), "error"),
    ("properties['component'] not in the descriptor", "6", "py", in_emit("_c = properties['component']"), "error"),
    ("return {'payload': mm} with no topic", "7", "py",
     lambda s: s.replace("{'payload': mm, 'topic': ''}", "{'payload': mm}"), "warning"),
    ("global in emit()", "8", "py", in_emit("global _addr"), "warning"),
    ("emit() not async", "9", "py",
     lambda s: s.replace("async def emit", "def emit").replace("await asyncio.sleep_ms(5)", "pass"), "warning"),
    ("emit() returns nothing", "9", "py",
     lambda s: s.replace("    return {'payload': mm, 'topic': ''}", "    pass"), "warning"),
    ("syntax error in lib/", "10", "lib", lambda s: s.replace("def to_mm(two):", "def to_mm(two)"), "error"),
    ("import busio", "12", "py", at_top("import busio"), "warning"),
    ("import board", "12", "py", at_top("import board"), "warning"),
    ("from typing import Optional", "12", "py", at_top("from typing import Optional"), "warning"),
    ("import dataclasses", "12", "py", at_top("import dataclasses"), "warning"),
    # Controls.
    ("control: syntax error in .node.py", "11", "py",
     lambda s: s.replace("async def emit(properties):", "async def emit(properties)"), "error"),
    ("control: time.sleep_ms in setup (must stay clean)", "1", "py", setup_sleep, "clean"),
    ("control: the good node unchanged", "-", "py", lambda s: s, "clean"),
]


def compile_case(cli, folder):
    r = subprocess.run(['node', cli, '--json', '--board', BOARD, '--custom-nodes', str(folder), str(folder / FLOW)],
                       capture_output=True, text=True)
    try:
        j = json.loads(r.stdout)[0]
    except (ValueError, IndexError, KeyError):
        return 'unreadable', (r.stdout + r.stderr).strip().splitlines()[:3]
    if not j['ok']:
        return 'error', [e['message'].splitlines()[0] for e in j['errors']]
    if j['warnings']:
        return 'warning', [w if isinstance(w, str) else json.dumps(w) for w in j['warnings']]
    return 'clean', []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', help='work folder outside this repository (default: a new temporary folder)')
    ap.add_argument('--markdown', action='store_true', help='print a Markdown table')
    a = ap.parse_args()
    cli = os.environ.get('THINGSTUDIO_COMPILE')
    if not cli or not os.path.isfile(cli):
        sys.exit('set THINGSTUDIO_COMPILE to a built thingstudio-compile.mjs')
    work = pathlib.Path(a.work or tempfile.mkdtemp(prefix='ts-compile-cases-')).resolve()
    repo = HERE.parents[2]
    if work == repo or repo in work.parents:
        sys.exit('--work must be outside this repository')
    work.mkdir(parents=True, exist_ok=True)

    rows, gaps = [], 0
    for i, (name, item, where, edit, wanted) in enumerate(CASES):
        d = work / f'case{i:02d}'
        if d.exists():
            shutil.rmtree(d)
        shutil.copytree(GOOD, d)
        p = d / 'tofdemo' / ('tof.node.py' if where == 'py' else 'lib/tofhelp.py')
        before = p.read_text()
        after = edit(before)
        if name != "control: the good node unchanged" and after == before:
            sys.exit(f'case "{name}": the edit changed nothing; good/ has changed under it')
        p.write_text(after)
        got, detail = compile_case(cli, d)
        # A warning wanted is also met by an error; an error wanted is not met by a warning.
        met = got == wanted or (wanted == 'warning' and got == 'error')
        gaps += not met
        rows.append((name, item, wanted, got, 'yes' if met else 'GAP', detail[0][:110] if detail else ''))

    if a.markdown:
        print('| Case | #40 item | Wanted | Got | Met | First message |')
        print('|---|---|---|---|---|---|')
        for r in rows:
            print('| ' + ' | '.join(c.replace('|', '\\|') for c in r) + ' |')
    else:
        for name, item, wanted, got, met, msg in rows:
            print(f'{name:50s} {item:>3s}  wanted {wanted:8s} got {got:8s} {met:4s} {msg}')
    print(f'\n{len(rows)} cases, {gaps} not met. Work folder: {work}')
    sys.exit(1 if gaps else 0)


if __name__ == '__main__':
    main()
