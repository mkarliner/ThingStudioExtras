#!/usr/bin/env python3
# neo6m/test/compile_test.py -- compile tests for the neo6m set. Copied from docs/templates/compile_test.py in
# ThingStudioExtras; docs/testing-custom-nodes.md there explains it. Stdlib only.
#
# Installs the bundle the way a user does (a copy of the bundle folder in a custom-nodes folder), then runs each case's
# flow through thingstudio-compile and checks the result. Uses only what the user guide's "Check a flow without the
# editor" documents: --custom-nodes, --board, --strict (warnings fail too) and the exit code (0 a valid flow, 1 a flow
# with errors, 2 a bad command or an unreadable file).
#
#   THINGSTUDIO_COMPILE=/path/to/editor/dist-cli/thingstudio-compile.mjs python3 -B neo6m/test/compile_test.py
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

# The board most cases compile for, as --board takes it (thingstudio-compile --list-boards).
BOARD = 'board:kitchen-sink-c3'

# Every flow in the bundle's examples/ folder, with the board it's for. Each must compile clean: no errors, no
# warnings (--strict). The test fails if the folder holds a flow that isn't listed here.
EXAMPLES = {
    'gps-debug.flow.json': BOARD,
    'gps-selftest.flow.json': BOARD,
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


def uart(cid='uart1', bus=1, tx=10, rx=7):
    return {'id': cid, 'type': 'thingstudio/config/uart', 'properties': {'bus': bus, 'tx': tx, 'rx': rx,
                                                                      'baudrate': 9600, 'rxbuf': 1024}}


def gps(name, mode='lines', tx=10, rx=7, outs=(0, 1)):
    """uart in -> gps fix -> a debug node on each output in outs."""
    nodes = [node('gps', 'thingstudio/uart_in', uartConfigId='uart1', mode=mode), node('fix', 'neo6m/gps_fix')]
    edges = [('gps', 0, 'fix', 0)]
    for o in outs:
        nodes.append(node('show%d' % o, 'thingstudio/debug', fullMessage=False))
        edges.append(('fix', o, 'show%d' % o, 0))
    return flow(name, nodes, edges, [uart(tx=tx, rx=rx)])


def gps_and_led(name, pin):
    f = gps(name)
    f['nodes'] += [node('tick', 'thingstudio/timer', intervalMs=1000), node('led', 'thingstudio/gpio_out', pin=pin)]
    f['edges'].append(['tick', 0, 'led', 0])
    f['layout'].update({'tick': {'pos': [0, 200]}, 'led': {'pos': [200, 200]}})
    return f


# (name, flow, expect). expect holds:
#   ok        True if the flow should compile, False if it should be refused (required)
#   errors    substrings, each of which must appear in the output (your compile hook's exact messages)
#   warnings  substrings, each of which must appear in the output, for a flow that compiles with warnings
#   clean     True: must also pass with --strict, so no warnings at all
#   board     the --board for this case, if not BOARD; None compiles for no board
CASES = [
    ('the basic flow', gps('basic'), {'ok': True, 'clean': True}),
    ('only the fix output wired', gps('fix-only', outs=(0,)), {'ok': True, 'clean': True}),
    ('only the has-fix output wired', gps('has-fix-only', outs=(1,)), {'ok': True, 'clean': True}),
    ('no board chosen', gps('no-board'), {'ok': True, 'board': None}),
    ('a Pico', gps('pico', tx=4, rx=5), {'ok': True, 'clean': True, 'board': 'board:pico'}),
    # The input is "any" so a function node can feed it (the self-test example); so the compile can't refuse bytes, and
    # the node says so on the board instead (node_test.py).
    ('uart in set to bytes', gps('bytes', mode='bytes'), {'ok': True}),
    ('a third output', gps('third', outs=(2,)), {'ok': False, 'errors': ['has no output 3']}),
    ('the GPS pins are claimed', gps_and_led('taken', 7), {'ok': False, 'errors': ['GPIO 7']}),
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
