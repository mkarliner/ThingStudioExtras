#!/usr/bin/env python3
# ld2410c/test/compile_test.py -- compile tests for the ld2410c set. Copied from docs/templates/compile_test.py in
# ThingStudioExtras; docs/testing-custom-nodes.md there explains it. Stdlib only.
#
# Installs the bundle the way a user does (a copy of the bundle folder in a custom-nodes folder), then runs each case's
# flow through thingstudio-compile and checks the result. Uses only what the user guide's "Check a flow without the
# editor" documents: --custom-nodes, --board, --strict (warnings fail too) and the exit code (0 a valid flow, 1 a flow
# with errors, 2 a bad command or an unreadable file).
#
#   THINGSTUDIO_COMPILE=/path/to/editor/dist-cli/thingstudio-compile.mjs python3 -B ld2410c/test/compile_test.py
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
# board from the user guide, the board for the hardware pass. A flow can use one UART on it, UART 1.
BOARD = 'board:kitchen-sink-c3'

# Every flow in the bundle's examples/ folder, with the board it's for. Each must compile clean: no errors, no
# warnings (--strict). The test fails if the folder holds a flow that isn't listed here.
EXAMPLES = {
    'presence-test.flow.json': BOARD,
    'gate-table.flow.json': BOARD,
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


def uart(cid='u1', bus=1, tx=5, rx=4, baudrate=256000, **more):
    props = dict({'bus': bus, 'tx': tx, 'rx': rx, 'baudrate': baudrate}, **more)
    return {'id': cid, 'type': 'thingstudio/config/uart', 'properties': {k: v for k, v in props.items()
                                                                        if v is not None}}


def radar(nid='radar', cfg='u1', **more):
    return node(nid, 'ld2410c/ld2410c', uartConfigId=cfg, **more)


def debug(nid='show'):
    return node(nid, 'thingstudio/debug', fullMessage=False)


def basic(config=None, **kw):
    return flow('basic', [radar(**kw), debug()], [('radar', 0, 'show', 0)], [config or uart()])


def beside(other, *configs, edges=()):
    """The basic flow with other nodes in it."""
    return flow('beside', [radar(), debug()] + other, [('radar', 0, 'show', 0)] + list(edges),
                list(configs) or [uart()])


def refused(*errors, **more):
    return dict({'ok': False, 'errors': list(errors)}, **more)


CLEAN = {'ok': True, 'clean': True}
TICK = node('tick', 'thingstudio/timer', intervalMs=1000)
MOVING9 = '50, 50, 40, 30, 20, 15, 15, 15, 15'

# (name, flow, expect). expect holds:
#   ok        True if the flow should compile, False if it should be refused (required)
#   errors    substrings, each of which must appear in the output (your compile hook's exact messages)
#   warnings  substrings, each of which must appear in the output, for a flow that compiles with warnings
#   clean     True: must also pass with --strict, so no warnings at all
#   board     the --board for this case, if not BOARD; None compiles for no board
CASES = [
    ('the basic flow', basic(), CLEAN),
    ('no board chosen', basic(), dict(CLEAN, board=None)),
    ('an ESP32 on UART 2', basic(uart(bus=2, tx=17, rx=16)), dict(CLEAN, board='processor:esp32')),
    ('a Pico on UART 0', basic(uart(bus=0, tx=0, rx=1)), dict(CLEAN, board='board:pico')),
    ('two sensors on two UARTs',
     flow('two', [radar(), radar('radar2', 'u2'), debug(), debug('show2')],
          [('radar', 0, 'show', 0), ('radar2', 0, 'show2', 0)], [uart(tx=17, rx=16), uart('u2', bus=2, tx=26, rx=25)]),
     dict(CLEAN, board='processor:esp32')),
] + [
    ('send ' + s, basic(send=s), CLEAN) for s in ('presence', 'state', 'interval', 'all')
] + [
    ('settings, all given', basic(settings='set', movingGate=4, stillGate=3, holdS=30, movingSensitivity=MOVING9,
                                  stillSensitivity='40,40,30,30,20,20,20'), CLEAN),
    ('settings, blank lists', basic(settings='set'), CLEAN),
    ('bad settings are ignored when kept', basic(settings='keep', movingSensitivity='nonsense'), CLEAN),
    ('no UART picked', basic(cfg=''), refused('ld2410c has no UART. Pick one, or add one with +.')),
    ('no TX pin', basic(uart(tx=None)), refused('UART 1 has no TX pin set -- set it in the UART settings')),
    ('no RX pin', basic(uart(rx=None)), refused('UART 1 has no RX pin set -- set it in the UART settings')),
    ('one pin for both', basic(uart(rx=5)), refused('UART 1 has TX and RX both on GPIO 5 -- they need a pin each')),
    ('UART 0 on an ESP32', basic(uart(bus=0)), refused("UART 0 can't be used on")),
    ('a chip with no UART', basic(), refused('has no UART a flow can use yet', board='board:xiao-nrf52840')),
    ('even parity', basic(uart(parity='even')),
     refused('UART 1 must have 8 data bits, no parity and 1 stop bit: the LD2410C has no other setting')),
    ('flow control', basic(uart(rts=0, cts=1)),
     refused('UART 1 has an RTS or CTS pin set -- leave both blank: the LD2410C has neither')),
    ('another baud rate', basic(uart(baudrate=115200)),
     {'ok': True, 'warnings': ['UART 1 is set to 115200 baud, and an LD2410C uses 256000 unless you have changed it']}),
    ('the default baud rate', basic(uart(baudrate=None)), {'ok': True, 'warnings': ['UART 1 is set to 9600 baud']}),
    ('two on one UART', flow('two', [radar(), radar('radar2'), debug()], [('radar', 0, 'show', 0),
                                                                         ('radar2', 0, 'show', 0)], [uart()]),
     refused('UART 1 is also used by node radar2: the sensor needs a UART to itself')),
    ('a uart in on the same UART', beside([node('ui', 'thingstudio/uart_in', uartConfigId='u1'), debug('show2')],
                                          edges=[('ui', 0, 'show2', 0)]),
     refused('UART 1 is also used by node ui: the sensor needs a UART to itself')),
    ('two settings for one UART', beside([node('ui', 'thingstudio/uart_in', uartConfigId='u2'), debug('show2')],
                                         uart(), uart('u2', tx=0, rx=1), edges=[('ui', 0, 'show2', 0)]),
     refused('two UART settings both say UART 1, and node ui uses the other -- give one of them another UART')),
    ('a second UART nobody uses', beside([], uart(), uart('u2', tx=0, rx=1)), CLEAN),
    ('the RX pin is claimed', beside([TICK, node('led', 'thingstudio/gpio_out', pin=4)], edges=[('tick', 0, 'led', 0)]),
     refused('GPIO 4: gpio_out led sets it up as output, but radar already has it as UART 1 RX')),
    ('the TX pin is claimed', beside([TICK, node('led', 'thingstudio/gpio_out', pin=5)], edges=[('tick', 0, 'led', 0)]),
     refused('GPIO 5: gpio_out led sets it up as output, but radar already has it as UART 1 TX')),
    ('moving gate 9', basic(settings='set', movingGate=9), refused('furthest moving gate')),
    ('still gate 1', basic(settings='set', stillGate=1), refused('furthest still gate')),
    ('half a second of hold', basic(settings='set', holdS=0.5),
     refused('hold time must be a whole number from 0 to 65535, got 0.5')),
    ('eight moving thresholds', basic(settings='set', movingSensitivity='50, 50, 40, 30, 20, 15, 15, 15'),
     refused('moving sensitivity must be 9 whole numbers from 0 to 100 with commas between, for gates 0 to 8, got "50, '
             '50, 40, 30, 20, 15, 15, 15"')),
    ('nine still thresholds', basic(settings='set', stillSensitivity=MOVING9),
     refused('still sensitivity must be 7 whole numbers from 0 to 100 with commas between, for gates 2 to 8, got')),
    ('a threshold of 101', basic(settings='set', stillSensitivity='101,40,30,30,20,20,20'),
     refused('still sensitivity must be 7 whole numbers')),
    ('an interval of 50 ms', basic(send='interval', everyMs=50), refused('every (ms)')),
    ('output not wired', flow('unwired', [radar()], configs=[uart()]),
     {'ok': True, 'warnings': ['sends its readings nowhere: wire its output to something']}),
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
