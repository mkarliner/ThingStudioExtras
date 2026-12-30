#!/usr/bin/env python3
# neo6m/test/vectors_test.py -- lib/nmea_fix.py against test/vectors/lines.json. From the repository root:
#
#   python3 -B neo6m/test/vectors_test.py
#   MICROPYPATH=neo6m/neo6m/lib $WORK/micropython/ports/unix/build-standard/micropython neo6m/test/vectors_test.py
#
# Exit 0 when every check passes.

import json
import sys

sys.path.insert(0, 'neo6m/neo6m/lib')
import nmea_fix

results = []


def same(got, want):
    if isinstance(want, dict):
        return isinstance(got, dict) and set(got) == set(want) and all(same(got[k], want[k]) for k in want)
    if isinstance(want, float):
        return isinstance(got, (int, float)) and abs(got - want) <= max(0.00002, abs(want) * 0.000001)
    return got == want and type(got) == type(want)


def check(name, got, want):
    ok = same(got, want)
    results.append(ok)
    if not ok:
        print('FAIL %s: got %r, want %r' % (name, got, want))


with open('neo6m/test/vectors/lines.json') as f:
    vectors = json.load(f)

for v in vectors['spec']:
    f = nmea_fix.fields(v['line'])
    check('spec checksum', f is not None, True)
    at = v['at'] if f else 0
    if f:
        check('spec lat', nmea_fix.degrees(f[at], f[at + 1]), v['degrees'][0])
        check('spec lon', nmea_fix.degrees(f[at + 2], f[at + 3]), v['degrees'][1])

for case in vectors['cases']:
    reader = nmea_fix.FixReader()
    for i, step in enumerate(case['steps']):
        fix, has_fix = reader.feed(step['line'])
        check('%s, line %d fix' % (case['name'], i + 1), fix, step['fix'])
        check('%s, line %d hasFix' % (case['name'], i + 1), has_fix, step['hasFix'])
    check('%s, problem' % case['name'], reader.problem, case['problem'])

print('neo6m vectors (%s): %d cases, %d checks, %s' % (
    sys.implementation.name, len(vectors['cases']), len(results),
    'all pass' if all(results) else '%d failed' % results.count(False)))
sys.exit(0 if all(results) else 1)
