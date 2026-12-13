#!/usr/bin/env python3
# vl53l0x/test/node_test.py -- the node's Python (vl53l0x.node.py) off the board, against the simulated sensor.
#
#   MICROPYPATH=vl53l0x/vl53l0x/lib:vl53l0x/test:$WORK/micropython/extmod $WORK/micropython/ports/unix/build-standard/micropython vl53l0x/test/node_test.py
#   python3 -B vl53l0x/test/node_test.py
#
# The node file runs as the user guide describes a custom node's Python (Writing custom nodes, "The behavior"): its
# top-level code once per node with `properties` and `runtime` in scope, then `emit(properties)` once per interval.
# The doubles do only what the guide says: `runtime.shared(kind, key, settings, make)` builds once and hands every
# later caller the same object ("Pins and buses"), and `runtime.report_status(id, status)` sets the node's status
# ("The descriptor", nodeId). `machine.I2C` returns the simulated sensor (test/sensor_model.py), and `print` is
# caught, as the console line the user reads.
# Exit 0 when every check passes.

import sys

try:
    import asyncio
    asyncio.sleep_ms
except AttributeError:
    async def _sleep_ms(ms):
        await asyncio.sleep(ms / 1000)
    asyncio.sleep_ms = _sleep_ms

try:
    import os
    HERE = os.path.dirname(os.path.abspath(__file__))
    sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'vl53l0x', 'lib')]
    NODE = os.path.join(os.path.dirname(HERE), 'vl53l0x', 'vl53l0x.node.py')
except (ImportError, AttributeError):
    HERE = __file__.rsplit('/', 1)[0] if '/' in __file__ else '.'
    NODE = HERE + '/../vl53l0x/vl53l0x.node.py'

from sensor_model import SensorModel

results = []


def check(name, ok, detail=''):
    results.append(ok)
    if not ok:
        print('FAIL %s %r' % (name, detail))


class Machine:
    """machine, as far as the node uses it: I2C(bus, scl=, sda=, freq=) and Pin(n)."""

    def __init__(self, sensor):
        self.sensor = sensor
        self.made = []

    def Pin(self, n):
        return ('pin', n)

    def I2C(self, bus, scl=None, sda=None, freq=None):
        self.made.append((bus, scl, sda, freq))
        return self.sensor


class Runtime:
    def __init__(self):
        self.objects = {}
        self.statuses = []

    def shared(self, kind, key, settings=None, make=None):
        k = (kind, key)
        if k not in self.objects:
            if make is None:
                raise KeyError(k)
            self.objects[k] = (settings, make())
        elif settings is not None and self.objects[k][0] != settings:
            raise ValueError('%s %s set up two ways: %r and %r' % (kind, key, self.objects[k][0], settings))
        return self.objects[k][1]

    def report_status(self, node_id, status):
        self.statuses.append((node_id, status))


def load(sensor, profile='speed', offset=0):
    with open(NODE) as f:
        body = f.read()
    src = 'def _setup(properties, runtime):\n' + ''.join('    ' + line + '\n' for line in body.split('\n')) + \
          '    return emit\n'
    machine = Machine(sensor)
    sys.modules['machine'] = machine
    lines = []
    g = {'print': lambda *a: lines.append(' '.join(str(x) for x in a))}
    exec(src, g)
    rt = Runtime()
    props = {'i2cConfigId': {'bus': 0, 'scl': 5, 'sda': 4, 'freq': 100000}, 'profile': profile,
             'intervalMs': 500, 'offsetMm': offset, 'nodeId': 'tof'}
    emit = g['_setup'](props, rt)
    return emit, props, rt, lines, machine


def emit_once(emit, props):
    return asyncio.run(emit(props))


# The bus comes from the config, once.
sensor = SensorModel(absent=True)
emit, props, rt, lines, machine = load(sensor)
check('bus built from the config', machine.made == [(0, ('pin', 5), ('pin', 4), 100000)], machine.made)

# Nothing at 0x29: no message, the dot says disconnected, one console line however many intervals.
check('absent sends nothing', emit_once(emit, props) is None)
check('absent again', emit_once(emit, props) is None)
check('absent status', rt.statuses == [('tof', 'disconnected')], rt.statuses)
check('absent one line', len(lines) == 1 and lines[0].startswith(
    'vl53l0x: no reply at 0x29 on I2C bus 0 (') and lines[0].endswith(
    ') -- check the wiring, the SCL and SDA pins and the sensor\'s power'), lines)

# Plugged in: the next interval sets it up and reads.
sensor.absent = False
check('reading', emit_once(emit, props) == {'payload': 300, 'topic': ''})
check('connected', rt.statuses[-1] == ('tof', 'connected'), rt.statuses)
check('reading again', emit_once(emit, props) == {'payload': 300, 'topic': ''})
check('connected once', rt.statuses.count(('tof', 'connected')) == 1, rt.statuses)

# No target: nothing sent, still connected, nothing printed.
n = len(lines)
sensor.regs[(0, 0x1E)], sensor.regs[(0, 0x1F)] = 0x1F, 0xFF
check('no target', emit_once(emit, props) is None)
check('no target stays connected', rt.statuses[-1] == ('tof', 'connected') and len(lines) == n, rt.statuses)
sensor.regs[(0, 0x1E)], sensor.regs[(0, 0x1F)] = 0x00, 0x96
check('target back', emit_once(emit, props) == {'payload': 150, 'topic': ''})

# A measurement that never finishes: error, a line, and the next interval starts again from set-up.
sensor.stuck = True
check('stuck sends nothing', emit_once(emit, props) is None)
check('stuck status', rt.statuses[-1] == ('tof', 'error'), rt.statuses)
check('stuck line', lines[-1].startswith('vl53l0x: no measurement from the sensor on I2C bus 0 (no answer within '
                                         '500 ms) -- it will be set up again'), lines[-1])
sensor.stuck = False
check('recovers', emit_once(emit, props) == {'payload': 150, 'topic': ''})
check('recovers connected', rt.statuses[-1] == ('tof', 'connected'), rt.statuses)

# The offset comes off every reading, and a reading never goes below 0.
emit, props, rt, lines, machine = load(SensorModel(), offset=50)
check('offset', emit_once(emit, props) == {'payload': 250, 'topic': ''})
emit, props, rt, lines, machine = load(SensorModel(distance_mm=30), offset=50)
check('offset floor', emit_once(emit, props) == {'payload': 0, 'topic': ''})
emit, props, rt, lines, machine = load(SensorModel(), offset=-20)
check('negative offset', emit_once(emit, props) == {'payload': 320, 'topic': ''})

# Another chip at 0x29.
emit, props, rt, lines, machine = load(SensorModel(model_id=0xAA))
check('wrong chip sends nothing', emit_once(emit, props) is None)
check('wrong chip status', rt.statuses == [('tof', 'error')], rt.statuses)
check('wrong chip line', lines == ["vl53l0x: the chip at 0x29 on I2C bus 0 isn't a VL53L0X (model id 0xAA, "
                                   "expected 0xEE) -- a VL53L1X or VL6180X needs a different node"], lines)

# A sensor that never finishes its set-up.
emit, props, rt, lines, machine = load(SensorModel(stuck=True))
check('stuck set-up sends nothing', emit_once(emit, props) is None)
check('stuck set-up line', lines == ["vl53l0x: the sensor on I2C bus 0 didn't finish its set-up (vhv: no answer "
                                     "within 500 ms) -- power-cycle the sensor; if it keeps failing, check its "
                                     "supply and wiring"], lines)

print('vl53l0x node (%s): %d checks, %s' % (sys.implementation.name, len(results),
                                            'all pass' if all(results) else '%d failed' % results.count(False)))
sys.exit(0 if all(results) else 1)
