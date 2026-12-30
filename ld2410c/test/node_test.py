#!/usr/bin/env python3
# ld2410c/test/node_test.py -- the node's Python (ld2410c.node.py) off the board, against the simulated sensor.
# From the repository root, under Python 3 and the pinned MicroPython's unix port:
#
#   python3 -B ld2410c/test/node_test.py
#   MICROPYPATH=ld2410c/ld2410c/lib:ld2410c/test:$WORK/micropython/extmod $WORK/micropython/ports/unix/build-standard/micropython ld2410c/test/node_test.py
#
# The node file runs as the user guide describes (Writing custom nodes, "The behavior", "Event-driven sources"): its
# top-level code once with `properties` and `runtime` in scope, then wait() and emit() in turn. The doubles do only
# what the guide says of runtime.shared, runtime.register_cleanup and runtime.report_status. asyncio.sleep_ms moves a
# simulated clock on, so a wait of seconds takes none, and a wait with no sleep in it would never end.
# Exit 0 when every check passes.

import sys

sys.path[:0] = ['ld2410c/test', 'ld2410c/ld2410c/lib']
import asyncio
from sensor_model import Clock, SensorModel


async def _sleep_ms(ms):
    Clock.now += ms
    if Clock.now > Clock.limit:
        raise Overrun()
    await asyncio.sleep(0)

asyncio.sleep_ms = _sleep_ms


class Overrun(Exception):
    pass


class Time:
    ticks_ms = staticmethod(lambda: Clock.now)
    ticks_diff = staticmethod(lambda a, b: a - b)


results = []


def check(name, got, want):
    results.append(got == want)
    if got != want:
        print('FAIL %s: got %r, want %r' % (name, got, want))


class Machine:
    def __init__(self, sensor):
        self.made = []
        self.sensor = sensor

    def Pin(self, n):
        return 'pin %d' % n

    def UART(self, num, **kw):
        self.made.append((num, kw))
        self.sensor.deinit = lambda: None
        return self.sensor


class Runtime:
    def __init__(self):
        self.shares, self.statuses, self.cleanups = [], [], []

    def shared(self, kind, key, settings=None, make=None):
        self.shares.append((kind, key, settings))
        return make()

    def register_cleanup(self, name, fn):
        self.cleanups.append(name)

    def report_status(self, node_id, status):
        self.statuses.append((node_id, status))


class Node:
    def __init__(self, sensor, **props):
        with open('ld2410c/ld2410c/ld2410c.node.py') as f:
            body = f.read()
        self.sensor, self.rt, self.lines = sensor, Runtime(), []
        self.machine = Machine(sensor)
        sys.modules['machine'], sys.modules['time'] = self.machine, Time
        self.props = {'uartConfigId': {'bus': 1, 'tx': 5, 'rx': 4, 'baudrate': 256000}, 'send': 'presence',
                      'everyMs': 1000, 'nodeId': 'radar'}
        self.props.update(props)
        g = {'print': lambda *a: self.lines.append(' '.join([str(x) for x in a]))}
        exec('def _setup(properties, runtime):\n' + ''.join(['    ' + x + '\n' for x in body.split('\n')]) +
             '    return wait, emit\n', g)
        self.wait, self.emit = g['_setup'](self.props, self.rt)

    def next(self, within=10000):
        """The next message, or None if none is sent within so many simulated ms."""
        Clock.limit = Clock.now + within

        async def go():
            await self.wait(self.props)
            return await self.emit(self.props)
        try:
            return asyncio.run(go())
        except Overrun:
            return None


# The UART is built once from the config, with the settings the built-in UART nodes use, and closed on a redeploy.
s = SensorModel()
n = Node(s)
check('uart', n.machine.made, [(1, {'baudrate': 256000, 'bits': 8, 'parity': None, 'stop': 1, 'tx': 'pin 5', 'rx': 'pin 4', 'rxbuf': 512})])
check('shared', n.rt.shares, [('uart', 1, (5, 4, None, None, 256000, 8, 'none', 1, 512))])
check('cleanup', n.rt.cleanups, ['uart-1'])

# The first message: nobody there, with everything the sensor says.
m = n.next()
check('first message', m, {
    'payload': False, 'topic': '', 'state': 'none', 'distance': None, 'movingDistance': None, 'movingEnergy': 3,
    'stillDistance': None, 'stillEnergy': 4, 'movingGates': [10, 11, 12, 13, 14, 15, 16, 17, 18],
    'stillGates': [20, 21, 22, 23, 24, 25, 26, 27, 28], 'light': 90, 'out': False,
    'sensor': {'firmware': '1.02.22062416', 'gateCm': 75, 'movingGate': 8, 'stillGate': 8, 'holdS': 5,
               'movingSensitivity': [50, 50, 40, 30, 20, 15, 15, 15, 15],
               'stillSensitivity': [0, 0, 40, 40, 30, 30, 20, 20, 20]}})
check('keep writes nothing', s.writes, [])
check('the set-up, in order', s.commands, [0xFF, 0xA0, 0x61, 0xAB, 0x62, 0xFE])
check('connected', (n.rt.statuses, n.lines), ([('radar', 'connected')], []))

# presence: only arrivals and departures.
check('no news', n.next(), None)
s.state = 1
m = n.next()
check('arrives', (m['payload'], m['state'], m['distance'], m['movingDistance'], m['stillDistance'], m['out']), (True, 'moving', 120, 120, None, True))
s.state = 2
check('sits down', n.next(), None)
s.state = 0
check('leaves', n.next()['payload'], False)

# state: each change of state.
s = SensorModel()
n = Node(s, send='state')
got = []
for state in (0, 1, 3, 2, 0):
    s.state = state
    m = n.next()
    got.append((m['state'], m['movingDistance'], m['stillDistance']))
check('states', got, [('none', None, None), ('moving', 120, None), ('both', 120, 150), ('still', None, 150), ('none', None, None)])
check('same state', n.next(), None)

# The noise-measuring states aren't readings, and the sensor isn't taken for silent.
s.state = 4
check('noise measurement', n.next(), None)
check('noise measurement stays connected', n.rt.statuses, [('radar', 'connected')])

# interval and all.
s = SensorModel()
n = Node(s, send='interval')
n.next()
t0 = Clock.now
for _ in range(5):
    n.next()
check('interval', 5000 <= Clock.now - t0 <= 5600, True)
n = Node(SensorModel(), send='all')
n.next()
t0 = Clock.now
for _ in range(20):
    n.next()
check('every report', 1800 <= Clock.now - t0 <= 2100, True)

# Settings: only what differs is written, then nothing on the next deploy.
want = {'movingGate': 4, 'stillGate': 3, 'holdS': 30, 'movingSensitivity': [50, 50, 40, 30, 25, 15, 15, 15, 15], 'stillSensitivity': None}
s = SensorModel()
m = Node(s, want=want).next()
check('written', s.writes, [(0x60, (4, 3, 30)), (0x64, (4, 25, 30))])
check('reported back', [m['sensor'][k] for k in ('movingGate', 'stillGate', 'holdS', 'movingSensitivity')], [4, 3, 30, want['movingSensitivity']])
check('nine gates still', (len(m['movingGates']), len(m['stillGates'])), (9, 9))
s.writes.clear()
Node(s, want=want).next()
check('not written again', s.writes, [])
s = SensorModel()
s.forgets = True
n = Node(s, want=want)
check('not kept', n.next(3000), None)
check('not kept line', n.lines, ["ld2410c: the sensor on UART 1 didn't keep its new settings (they read back different) -- power-cycle it; if it keeps failing, set 'sensor settings' to leave them as they are"])
s = SensorModel()
s.resolution = 1
check('20 cm gates', Node(s).next()['sensor']['gateCm'], 20)

# Failures. Each: no message, a status, one line however long it lasts, and a recovery with no redeploy.
NO_REPLY = "ld2410c: no reply from the sensor on UART 1 -- check its 5 V supply, that its TX goes to GPIO 4 and its RX to GPIO 5, and the UART's baud rate (now 256000; the sensor's is 256000 unless it was changed)"
s = SensorModel()
s.absent = True
n = Node(s)
check('absent', (n.next(60000), n.rt.statuses, n.lines), (None, [('radar', 'disconnected')], [NO_REPLY]))
s.absent = False
check('plugged in', (n.next()['payload'], n.rt.statuses[-1]), (False, ('radar', 'connected')))

s = SensorModel()
s.deaf = True
n = Node(s)
check('deaf', (n.next(30000), n.rt.statuses, n.lines), (None, [('radar', 'error')], ["ld2410c: the sensor on UART 1 sends reports but doesn't answer commands -- check the wire from GPIO 5 to its RX"]))

s = SensorModel()
s.ignores = (0x61,)
n = Node(s)
check('stops in set-up', (n.next(30000), n.rt.statuses, n.lines), (None, [('radar', 'error')], ['ld2410c: the sensor on UART 1 stopped partway through its set-up (read settings: no answer within 500 ms) -- trying again every 5 s; if it keeps failing, power-cycle it']))
s = SensorModel()
s.refuses = (0x62,)
n = Node(s)
n.next(3000)
check('refused', n.lines, ['ld2410c: the sensor on UART 1 stopped partway through its set-up (engineering reports: the sensor refused it) -- trying again every 5 s; if it keeps failing, power-cycle it'])

# Unplugged while running, then back.
s = SensorModel()
n = Node(s)
n.next()
s.absent = True
check('unplugged', (n.next(30000), n.rt.statuses[1]), (None, ('radar', 'disconnected')))
check('unplugged lines', n.lines, ['ld2410c: no reports from the sensor on UART 1 for 2 s -- check its 5 V supply and its wiring', NO_REPLY])
s.absent = False
s.power_cycle()
check('back', (n.next()['payload'], n.rt.statuses[-1]), (False, ('radar', 'connected')))

# The sensor restarts by itself: basic reports, so it is set up again.
s.power_cycle()
s.state = 1
check('restarted', n.next()['state'], 'moving')
check('restarted line', n.lines[-1], 'ld2410c: the sensor on UART 1 went back to basic reports, so it has restarted -- setting it up again; if this repeats, check that its 5 V supply can give 200 mA')
check('restarted, connected', n.rt.statuses[-1], ('radar', 'connected'))

# Slow to start, as when the board and the sensor are switched on together.
s = SensorModel()
s.ignores = (0xFF,)
n = Node(s)
s.silent_until = Clock.now + 1000
real_write = s.write
def write(data):
    if Clock.now >= s.silent_until:
        s.ignores = ()
    return real_write(data)
s.write = write
check('slow start', (n.next()['payload'], n.lines), (False, []))

print('ld2410c node (%s): %d checks, %s' % (sys.implementation.name, len(results), 'all pass' if all(results) else '%d failed' % results.count(False)))
sys.exit(0 if all(results) else 1)
