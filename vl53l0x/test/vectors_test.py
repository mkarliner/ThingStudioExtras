#!/usr/bin/env python3
# vl53l0x/test/vectors_test.py -- the driver (lib/vl53l0x.py) off the board.
#
# Runs under MicroPython's unix port (the interpreter the board runs) and under Python 3:
#
#   MICROPYPATH=vl53l0x/vl53l0x/lib:vl53l0x/test:$WORK/micropython/extmod $WORK/micropython/ports/unix/build-standard/micropython vl53l0x/test/vectors_test.py
#   python3 -B vl53l0x/test/vectors_test.py
#
# Checks, against test/vectors/reference.json (Pololu's own library run on the same simulated sensor, made by
# tools/make-reference.sh):
#  1. the timeout arithmetic, input by input;
#  2. for each range profile, start() then read_mm() leaves exactly the registers Pololu's init(), profile settings
#     and readRangeSingleMillimeters() leave, and reads the same distance;
# and on its own:
#  3. set up for one profile and then another, the sensor ends up as if it had only had the second;
#  4. each failure: nothing at the address (OSError), the wrong chip (SensorError 'id'), a sensor that never
#     finishes (SensorError, within the limit, without blocking), and the readings that mean no distance.
# Exit 0 when every check passes.

import sys

try:
    import asyncio
    asyncio.sleep_ms
except AttributeError:          # Python 3: the board's asyncio.sleep_ms, by its documented meaning
    async def _sleep_ms(ms):
        await asyncio.sleep(ms / 1000)
    asyncio.sleep_ms = _sleep_ms

try:
    import os
    HERE = os.path.dirname(os.path.abspath(__file__))
    sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'vl53l0x', 'lib')]
    REFERENCE = os.path.join(HERE, 'vectors', 'reference.json')
except (ImportError, AttributeError):   # MicroPython: MICROPYPATH carries the paths
    HERE = __file__.rsplit('/', 1)[0] if '/' in __file__ else '.'
    REFERENCE = HERE + '/vectors/reference.json'

import json
import time
import vl53l0x
from sensor_model import SensorModel

results = []


def check(name, ok, detail=''):
    results.append(ok)
    if not ok:
        print('FAIL %s %s' % (name, detail))


def run(coro):
    return asyncio.run(coro)


with open(REFERENCE) as f:
    ref = json.load(f)

# 1. arithmetic
for reg, want in ref['decode_timeout']:
    check('decode_timeout(%d)' % reg, vl53l0x.decode_timeout(reg) == want, (vl53l0x.decode_timeout(reg), want))
for m, want in ref['encode_timeout']:
    check('encode_timeout(%d)' % m, vl53l0x.encode_timeout(m) == want, (vl53l0x.encode_timeout(m), want))
for m, p, want in ref['mclks_to_us']:
    got = vl53l0x.mclks_to_us(m, p)
    check('mclks_to_us(%d, %d)' % (m, p), got == want, (got, want))
for u, p, want in ref['us_to_mclks']:
    got = vl53l0x.us_to_mclks(u, p)
    check('us_to_mclks(%d, %d)' % (u, p), got == want, (got, want))


async def start_and_read(model, profile):
    s = vl53l0x.VL53L0X(model)
    await s.start(profile)
    return s, await s.read_mm()


# 2. each profile against Pololu
check('profiles match', sorted(ref['profiles']) == sorted(vl53l0x.PROFILES), sorted(ref['profiles']))
for name in sorted(vl53l0x.PROFILES):
    want = ref['profiles'][name]
    check('reference %s ran' % name, want['ok'])
    model = SensorModel()
    s, mm = run(start_and_read(model, name))
    got = model.dump()
    diff = [r for r in want['registers'] if r not in got] + [r for r in got if r not in want['registers']]
    check('registers %s' % name, not diff, 'differ (page, register, value): %r' % diff[:12])
    check('distance %s' % name, mm == want['mm'], (mm, want['mm']))
    check('budget %s' % name, s.budget_us == want['budget_us'], (s.budget_us, want['budget_us']))

# 3. a second profile on the same sensor, as after a redeploy without a power cycle
for first in sorted(vl53l0x.PROFILES):
    for second in sorted(vl53l0x.PROFILES):
        model = SensorModel()
        run(start_and_read(model, first))
        run(start_and_read(model, second))
        want = ref['profiles'][second]['registers']
        got = model.dump()
        diff = [r for r in want if r not in got] + [r for r in got if r not in want]
        check('%s then %s' % (first, second), not diff, 'differ: %r' % diff[:12])

# 4. failures
try:
    run(start_and_read(SensorModel(absent=True), 'default'))
    check('absent', False, 'no error')
except OSError:
    check('absent', True)

try:
    run(start_and_read(SensorModel(model_id=0xAA), 'default'))
    check('wrong chip', False, 'no error')
except vl53l0x.SensorError as e:
    check('wrong chip', e.step == 'id' and e.detail == 'model id 0xAA', (e.step, e.detail))


async def ticker(stop, ticks):
    while not stop['done']:
        ticks[0] += 1
        await asyncio.sleep_ms(10)


async def stuck_start():
    # A sensor that never finishes a measurement: start() must give up after its limit, and other tasks must run
    # meanwhile (user guide, Writing custom nodes, "Don't block").
    stop = {'done': False}
    ticks = [0]
    t = asyncio.create_task(ticker(stop, ticks))
    t0 = time.ticks_ms() if hasattr(time, 'ticks_ms') else int(time.time() * 1000)
    err = None
    try:
        await vl53l0x.VL53L0X(SensorModel(stuck=True)).start('default')
    except vl53l0x.SensorError as e:
        err = e
    t1 = time.ticks_ms() if hasattr(time, 'ticks_ms') else int(time.time() * 1000)
    stop['done'] = True
    await t
    return err, t1 - t0, ticks[0]


err, ms, ticks = run(stuck_start())
check('stuck start fails', err is not None and err.step == 'vhv', err)
check('stuck start within limit', vl53l0x.WAIT_MS <= ms < vl53l0x.WAIT_MS + 400, ms)
check('stuck start does not block', ticks >= vl53l0x.WAIT_MS // 10 // 2, ticks)


async def stuck_read():
    model = SensorModel()
    s = vl53l0x.VL53L0X(model)
    await s.start('speed')
    model.stuck = True
    try:
        await s.read_mm()
    except vl53l0x.SensorError as e:
        return e
    return None


e = run(stuck_read())
check('stuck read fails', e is not None and e.step == 'range', e)

for status, raw, want in ((0x58, b'\x01\x2c', 300), (0x58, b'\x00\x00', 0), (0x58, b'\x1f\xfe', None),
                          (0x58, b'\x1f\xff', None), (0x58, b'\x1f\xfd', 8189), (0x20, b'\x01\x2c', None),
                          (0x5A, b'\x01\x2c', 300), (0x60, b'\x01\x2c', None)):
    check('range_mm(0x%02X, %r)' % (status, raw), vl53l0x.range_mm(status, raw) == want,
          vl53l0x.range_mm(status, raw))

print('vl53l0x vectors (%s): %d checks, %s' % (sys.implementation.name, len(results),
                                               'all pass' if all(results) else '%d failed' % results.count(False)))
sys.exit(0 if all(results) else 1)
