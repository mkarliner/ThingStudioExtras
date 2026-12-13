#!/usr/bin/env python3
# vl53l0x/test/compile_test.py -- compile tests for the vl53l0x set. Copied from docs/templates/compile_test.py in
# ThingStudioExtras; docs/testing-custom-nodes.md there explains it. Stdlib only.
#
# Installs the bundle the way a user does (a copy of the bundle folder in a custom-nodes folder), then runs each case's
# flow through thingstudio-compile and checks the result. Uses only what the user guide's "Check a flow without the
# editor" documents: --custom-nodes, --board, --strict (warnings fail too) and the exit code (0 a valid flow, 1 a flow
# with errors, 2 a bad command or an unreadable file).
#
#   THINGSTUDIO_COMPILE=/path/to/editor/dist-cli/thingstudio-compile.mjs python3 -B vl53l0x/test/compile_test.py
#
# Exit 0 when every case passes, 1 when one fails, 2 when the test can't run.

import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SET_DIR = os.path.dirname(HERE)
BUNDLE = os.path.join(SET_DIR, os.path.basename(SET_DIR))
CLI = os.environ.get('THINGSTUDIO_COMPILE', '')

# The board most cases compile for, as --board takes it (thingstudio-compile --list-boards): the kitchen-sink
# board from the user guide, the board for the hardware pass. It has one I2C bus.
BOARD = 'board:kitchen-sink-c3'

# Every flow in the bundle's examples/ folder, with the board it's for. Each must compile clean: no errors, no
# warnings (--strict). The test fails if the folder holds a flow that isn't listed here.
EXAMPLES = {
    'distance-debug.flow.json': BOARD,
}


def node(nid, kind, **properties):
    """A node in a flow file (user guide, "Writing flows with an AI assistant", "The flow file"). For a custom node,
    kind is the `type` in its descriptor; take built-in kinds and their properties from --describe."""
    return {'id': nid, 'type': kind, 'properties': properties}


def flow(name, nodes, edges=(), configs=()):
    """A flow file: edges are (fromId, outputNumber, toId, inputNumber), ports counted from 0."""
    layout = {n['id']: {'pos': [200 * i, 0]} for i, n in enumerate(nodes)}
    return {'formatVersion': 1, 'flowName': name, 'nodes': list(nodes), 'edges': [list(e) for e in edges],
            'configs': list(configs), 'layout': layout}


def bus(cid='i2c0', number=0, scl=5, sda=4, freq=100000):
    props = {'bus': number, 'scl': scl, 'sda': sda, 'freq': freq}
    return {'id': cid, 'type': 'thingstudio/config/i2c-bus', 'properties': {k: v for k, v in props.items()
                                                                          if v is not None}}


def tof(nid='tof', cfg='i2c0', profile='default', interval=500, **more):
    return node(nid, 'vl53l0x/vl53l0x', i2cConfigId=cfg, profile=profile, intervalMs=interval, **more)


def debug(nid='show'):
    return node(nid, 'thingstudio/debug', fullMessage=False)


def basic(name='basic', **kw):
    return flow(name, [tof(**kw), debug()], [('tof', 0, 'show', 0)], [bus()])


NO_BUS = 'vl53l0x has no I2C bus. Pick one, or add one with +.'
SAME_BUS = 'node tof2 is already a vl53l0x on I2C bus 0: every VL53L0X answers at 0x29, so a bus takes one'
UNWIRED = 'sends its readings nowhere: wire its output to something'

# (name, flow, expect). expect holds:
#   ok        True if the flow should compile, False if it should be refused (required)
#   errors    substrings, each of which must appear in the output (your compile hook's exact messages)
#   warnings  substrings, each of which must appear in the output, for a flow that compiles with warnings
#   clean     True: must also pass with --strict, so no warnings at all
#   board     the --board for this case, if not BOARD; None compiles for no board
CASES = [
    ('the basic flow', basic(), {'ok': True, 'clean': True}),
    ('no board chosen', basic(), {'ok': True, 'clean': True, 'board': None}),
    ('a Pico', basic(), {'ok': True, 'clean': True, 'board': 'board:pico'}),
] + [
    ('profile %s' % p, basic('profile-' + p, profile=p), {'ok': True, 'clean': True})
    for p in ('default', 'long', 'accuracy', 'speed')
] + [
    ('an offset', basic('offset', offsetMm=50), {'ok': True, 'clean': True}),
    ('a negative offset', basic('offset-neg', offsetMm=-20), {'ok': True, 'clean': True}),
    ('no I2C bus picked', flow('no-bus', [tof(cfg=''), debug()], [('tof', 0, 'show', 0)], [bus()]),
     {'ok': False, 'errors': [NO_BUS]}),
    ('the bus has no SCL pin', flow('no-scl', [tof(), debug()], [('tof', 0, 'show', 0)], [bus(scl=None)]),
     {'ok': False, 'errors': ['I2C bus 0 has no SCL pin set -- set it in the bus settings']}),
    ('the bus has no SDA pin', flow('no-sda', [tof(), debug()], [('tof', 0, 'show', 0)], [bus(sda=None)]),
     {'ok': False, 'errors': ['I2C bus 0 has no SDA pin set -- set it in the bus settings']}),
    ('two on one bus', flow('two', [tof(), tof('tof2'), debug(), debug('show2')],
                            [('tof', 0, 'show', 0), ('tof2', 0, 'show2', 0)], [bus()]),
     {'ok': False, 'errors': [SAME_BUS]}),
    ('two on two buses', flow('two-buses', [tof(), tof('tof2', cfg='i2c1'), debug(), debug('show2')],
                              [('tof', 0, 'show', 0), ('tof2', 0, 'show2', 0)],
                              [bus(), bus('i2c1', number=1, scl=3, sda=2)]),
     {'ok': True, 'clean': True, 'board': 'board:pico'}),
    ('the bus pins are claimed', flow('scl-taken', [tof(), debug(), node('tick', 'thingstudio/timer', intervalMs=1000),
                                                    node('led', 'thingstudio/gpio_out', pin=5)],
                                      [('tof', 0, 'show', 0), ('tick', 0, 'led', 0)], [bus()]),
     {'ok': False, 'errors': ['GPIO 5: gpio_out led sets it up as output, but tof already has it as I2C bus 0 SCL']}),
    ('a bme280 on the same bus', flow('with-bme280', [tof(), debug(),
                                                      node('bme', 'thingstudio/bme280', i2cConfigId='i2c0',
                                                           address=118, intervalMs=5000), debug('show2')],
                                      [('tof', 0, 'show', 0), ('bme', 0, 'show2', 0)], [bus()]),
     {'ok': True, 'clean': True}),
    ('output not wired', flow('unwired', [tof()], configs=[bus()]), {'ok': True, 'warnings': [UNWIRED]}),
]


def compile_flow(custom_nodes, path, board, strict):
    args = ['node', CLI, '--custom-nodes', custom_nodes]
    if board:
        args += ['--board', board]
    if strict:
        args.append('--strict')
    r = subprocess.run(args + [path], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def run_case(custom_nodes, scratch, name, flow_or_path, expect):
    if isinstance(flow_or_path, str):
        path = flow_or_path
    else:
        path = os.path.join(scratch, 'case.flow.json')
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(flow_or_path, f, indent=2)
    board = expect.get('board', BOARD)
    problems = []
    rc, out = compile_flow(custom_nodes, path, board, strict=False)
    if rc == 2:
        problems.append('thingstudio-compile could not run the case (exit 2)')
    elif (rc == 0) != expect['ok']:
        problems.append('wanted %s, got exit %d' % ('a valid flow' if expect['ok'] else 'errors', rc))
    for want in expect.get('errors', []) + expect.get('warnings', []):
        if want not in out:
            problems.append('wanted %r in the output' % want)
    if not problems and expect.get('clean'):
        rc, strict_out = compile_flow(custom_nodes, path, board, strict=True)
        if rc != 0:
            problems.append('not clean: fails with --strict')
            out = strict_out
    if problems:
        print('FAIL %s: %s\n%s' % (name, '; '.join(problems), out))
        return False
    print('ok   %s' % name)
    return True


def main():
    if not CLI or not os.path.exists(CLI):
        print('set THINGSTUDIO_COMPILE to editor/dist-cli/thingstudio-compile.mjs (user guide, "Check a flow without '
              'the editor")')
        return 2
    examples_dir = os.path.join(BUNDLE, 'examples')
    found = sorted(f for f in os.listdir(examples_dir) if f.endswith('.flow.json')) if os.path.isdir(
        examples_dir) else []
    missing = [f for f in found if f not in EXAMPLES]

    cases = [('example ' + f, os.path.join(examples_dir, f), {'ok': True, 'clean': True, 'board': b})
             for f, b in sorted(EXAMPLES.items())] + list(CASES)
    with tempfile.TemporaryDirectory() as scratch:
        custom_nodes = os.path.join(scratch, 'custom-nodes')
        shutil.copytree(BUNDLE, os.path.join(custom_nodes, os.path.basename(BUNDLE)))
        results = [run_case(custom_nodes, scratch, *c) for c in cases]

    for f in missing:
        print('FAIL example %s is not in EXAMPLES: every example flow is a test case' % f)
    failed = results.count(False) + len(missing)
    print('%s compile: %d cases, %s' % (os.path.basename(SET_DIR), len(results),
                                       'all pass' if not failed else '%d failed' % failed))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
