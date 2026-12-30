#!/usr/bin/env python3
# ld2410c/test/vectors_test.py -- lib/ld2410c.py's plain functions against docs/vectors/frames.json (docs/SPEC.md).
# From the repository root, under Python 3 and the pinned MicroPython's unix port:
#
#   python3 -B ld2410c/test/vectors_test.py
#   MICROPYPATH=ld2410c/ld2410c/lib:$WORK/micropython/extmod $WORK/micropython/ports/unix/build-standard/micropython ld2410c/test/vectors_test.py
#
# Exit 0 when every check passes.

import json
import sys

sys.path.insert(0, 'ld2410c/ld2410c/lib')
import ld2410c

results = []


def check(name, got, want):
    results.append(got == want)
    if got != want:
        print('FAIL %s: got %r, want %r' % (name, got, want))


def raw(text):
    return bytes.fromhex(text.replace(' ', ''))


def frames(*chunks):
    f = ld2410c.Frames()
    out = []
    for c in chunks:
        f.feed(c)
        while True:
            got = f.next()
            if not got:
                break
            out.append(got)
    return out


with open('ld2410c/docs/vectors/frames.json') as f:
    vectors = json.load(f)

for c in vectors['command']:
    value = ld2410c.fields(*c['fields']) if 'fields' in c else raw(c['value'])
    check('command ' + c['name'], ld2410c.command(c['word'], value), raw(c['frame']))

for c in vectors['report']:
    got = frames(raw(c['frame']))
    check('one report ' + c['name'], [k for k, _ in got], ['report'])
    report = ld2410c.parse_report(got[0][1])
    if report and report['gates']:
        report['gates'] = [list(g) for g in report['gates']]
    check('report ' + c['name'], report, c['expect'])

for c in vectors['firmware']:
    check('firmware ' + c['name'], ld2410c.parse_firmware(raw(c['answer'])), c['expect'])
for c in vectors['settings']:
    check('settings ' + c['name'], ld2410c.parse_settings(raw(c['answer'])), c['expect'])
for name, fn, data in (('firmware', ld2410c.parse_firmware, b'\x00\x01'), ('settings', ld2410c.parse_settings, b'\xaa\x08\x08\x08\x01')):
    try:
        fn(data)
        check('short ' + name, 'no error', 'an error')
    except ValueError as e:
        check('short ' + name, str(e), '%d bytes' % len(data))

# The splitter: a frame in any pieces, two at once, and its place found again after damage.
engineering = raw(vectors['report'][1]['frame'])
basic = raw(vectors['report'][0]['frame'])
answer = raw('fdfcfbfa0400620100000403 0201')
E1, B1, A1 = ('report', engineering[6:-4]), ('report', basic[6:-4]), ('answer', answer[6:-4])
check('a byte at a time', frames(*[engineering[i:i + 1] for i in range(len(engineering))]), [E1])
for cut in range(1, len(engineering)):
    check('cut at %d' % cut, frames(engineering[:cut], engineering[cut:] + basic), [E1, B1])
check('reports round an answer', frames(basic + answer + engineering), [B1, A1, E1])
check('starts mid-report', frames(engineering[20:] + basic), [B1])
check('a lost byte', frames(engineering[:15] + engineering[16:] + basic + engineering), [B1, E1])
check('an impossible length', frames(b'\xf4\xf3\xf2\xf1\xff\xff' + basic), [B1])
check('a report cut off after its header', frames(b'\xf4\xf3\xf2\xf1' + basic), [B1])
check('noise', frames(bytes(range(256)) * 3 + basic), [B1])
f = ld2410c.Frames()
for _ in range(200):
    f.feed(b'\x00' * 100)
    f.next()
check('noise is not kept', len(f._buf) <= 3, True)

# Only what differs is written, and gates 0 and 1 keep their still sensitivity.
now = vectors['settings'][0]['expect']
want = {'movingGate': 8, 'stillGate': 8, 'holdS': 5, 'movingSensitivity': None, 'stillSensitivity': None}
check('nothing to write', ld2410c.writes(now, want), [])
check('the same lists', ld2410c.writes(now, dict(want, movingSensitivity=now['movingSensitivity'], stillSensitivity=now['stillSensitivity'][2:])), [])
check('hold', ld2410c.writes(now, dict(want, holdS=30)), [(0x60, ld2410c.fields(8, 8, 30))])
check('one still gate', ld2410c.writes(now, dict(want, stillSensitivity=[40, 41, 30, 30, 20, 20, 20])), [(0x64, ld2410c.fields(3, 30, 41))])
check('moving gate 0', ld2410c.writes(now, dict(want, movingSensitivity=[100] + now['movingSensitivity'][1:])), [(0x64, ld2410c.fields(0, 100, 0))])

print('ld2410c vectors (%s): %d checks, %s' % (sys.implementation.name, len(results), 'all pass' if all(results) else '%d failed' % results.count(False)))
sys.exit(0 if all(results) else 1)
