#!/usr/bin/env python3
# neo6m/test/node_test.py -- the node's Python (gps_fix.node.py) off the board. From the repository root:
#
#   python3 -B neo6m/test/node_test.py
#   MICROPYPATH=neo6m/neo6m/lib:$WORK/micropython/extmod $WORK/micropython/ports/unix/build-standard/micropython neo6m/test/node_test.py
#
# The node file runs as the user guide describes a custom node's Python (Writing custom nodes, "The behavior"): its
# top-level code once with `properties` and `runtime` in scope, then `run(msg, properties)` once per message. The
# double has only what the guide gives: `runtime.report_status(id, status)`. `print` is caught, as the console.
# Exit 0 when every check passes.

import asyncio
import json
import sys

sys.path.insert(0, 'neo6m/neo6m/lib')
results = []


def check(name, ok, detail=''):
    results.append(bool(ok))
    if not ok:
        print('FAIL %s %r' % (name, detail))


class Runtime:
    def __init__(self):
        self.statuses = []

    def report_status(self, node_id, status):
        self.statuses.append((node_id, status))


class Node:
    def __init__(self):
        with open('neo6m/neo6m/gps_fix.node.py') as f:
            body = f.read()
        src = 'def _setup(properties, runtime):\n' + ''.join('    ' + s + '\n' for s in body.split('\n')) + \
              '    return run\n'
        self.console = []
        self.rt = Runtime()
        self.props = {'nodeId': 'fix'}
        g = {'print': lambda *a: self.console.append(' '.join(str(x) for x in a))}
        exec(src, g)
        self.run = g['_setup'](self.props, self.rt)

    def send(self, payload, topic=''):
        return asyncio.run(self.run({'payload': payload, 'topic': topic}, self.props))


with open('neo6m/test/vectors/lines.json') as f:
    cases = {c['name']: [s['line'] for s in c['steps']] for c in json.load(f)['cases']}
rmc, gga = cases['RMC then GGA']

n = Node()
check('quiet before the first line', n.rt.statuses == [] and n.console == [])
check('half an epoch sends nothing', n.send(rmc) is None)
check('connected on the first good sentence', n.rt.statuses == [('fix', 'connected')], n.rt.statuses)
out = n.send(gga, 'boat')
check('two outputs', isinstance(out, list) and len(out) == 2, out)
check('has fix', out[1] == {'payload': True, 'topic': 'boat'}, out)
check('fix', out[0]['topic'] == 'boat' and set(out[0]) == {
    'payload', 'topic', 'altitude', 'speed', 'course', 'satellites', 'hdop', 'quality', 'time'}, out)
n.send(rmc)
out = n.send(gga)
check('has fix sent once', out[1] is None and out[0] is not None, out)

for line in cases['20 lines of noise'] * 3:
    check('noise sends nothing', n.send(line) is None)
check('noise: one status, one line', n.rt.statuses[1:] == [('fix', 'error')] and len(n.console) == 1 and
      n.console[0].startswith('gps fix: the last 20 lines were not NMEA sentences -- check the baud rate'),
      (n.rt.statuses, n.console))
n.send(rmc)
check('noise over', n.rt.statuses[-1] == ('fix', 'connected') and len(n.console) == 1, n.rt.statuses)
check('and it still works', n.send(gga)[0] is not None)

n = Node()
for line in cases['no GGA'] * 3:
    n.send(line)
check('no GGA: said once', n.rt.statuses == [('fix', 'connected'), ('fix', 'error')] and len(n.console) == 1,
      (n.rt.statuses, n.console))

a, b = Node(), Node()
a.send(rmc)
check('two nodes share nothing', b.send(gga) is None)

for bad in (b'$GPRMC', None, 5):
    try:
        Node().send(bad)
        check('%r raises' % (bad,), False)
    except ValueError as e:
        check('%r message' % (bad,), str(e) == 'gps fix: the payload must be one line of text, got %s -- set "send" on '
              'the uart in node to one message per line' % type(bad).__name__, str(e))


# The self-test example: its two function nodes' code, with the node between them, must say PASS and nothing else.
def body(code):
    g = {}
    exec('def f(msg):\n' + ''.join('    ' + s + '\n' for s in code.split('\n')), g)
    return g['f']


with open('neo6m/neo6m/examples/gps-selftest.flow.json') as f:
    code = {x['id']: x['properties'].get('code') for x in json.load(f)['nodes']}
lines, verdict = body(code['lines']), body(code['check'])
n = Node()
said, flags = [], []
for i in range(1, 13):
    out = n.send(lines({'payload': i, 'topic': ''})['payload'])
    if out and out[0]:
        said.append(verdict(out[0])['payload'])
    if out and out[1]:
        flags.append(out[1]['payload'])
check('self-test example passes', len(said) == 4 and all(s.startswith('PASS 51.4769') for s in said), said)
check('self-test example flags', flags == [False, True, False, True], flags)

print('neo6m node (%s): %d checks, %s' % (sys.implementation.name, len(results),
                                          'all pass' if all(results) else '%d failed' % results.count(False)))
sys.exit(0 if all(results) else 1)
