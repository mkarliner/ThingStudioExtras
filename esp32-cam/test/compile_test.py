#!/usr/bin/env python3
# esp32-cam/test/compile_test.py -- compile tests.
#
# Runs flows through an installed ThingStudio's thingstudio-compile (user guide: "Check a flow without the editor"),
# with the bundle loaded the way a user installs it, and checks each result's errors and warnings. Stdlib only.
#
#   THINGSTUDIO_COMPILE=/path/to/editor/dist-cli/thingstudio-compile.mjs python3 esp32-cam/test/compile_test.py
#
# Exit 0 when every case passes.

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SET_DIR = os.path.dirname(HERE)
CLI = os.environ.get('THINGSTUDIO_COMPILE')
if not CLI:
    print('set THINGSTUDIO_COMPILE to editor/dist-cli/thingstudio-compile.mjs')
    sys.exit(2)

CAM = 'board:ai-thinker-esp32-cam'
WIFI = {'id': 'wifi1', 'type': 'thingstudio/config/wifi',
        'properties': {'credentialName': 'test', 'security': 'password'}}


def flow(name, nodes, edges, configs=(WIFI,)):
    layout = {n['id']: {'pos': [200 * i, 0]} for i, n in enumerate(nodes)}
    return {'formatVersion': 1, 'flowName': name, 'nodes': nodes, 'edges': [list(e) for e in edges],
            'layout': layout, 'configs': list(configs)}


def snap(nid='snap', **props):
    p = {'frameSize': 'VGA', 'quality': 80, 'vflip': False, 'hmirror': False, 'flash': False, 'timeoutMs': 5000}
    p.update(props)
    return {'id': nid, 'type': 'esp32cam/snapshot', 'properties': p}


def http_in(nid='req', path='/snapshot'):
    return {'id': nid, 'type': 'thingstudio/http_in',
            'properties': {'port': 80, 'path': path, 'method': 'GET', 'responseTimeoutMs': 10000,
                           'wifiConfigId': 'wifi1'}}


def reply(nid='reply'):
    return {'id': nid, 'type': 'thingstudio/http_response', 'properties': {}}


def gpio_out(nid, pin):
    return {'id': nid, 'type': 'thingstudio/gpio_out', 'properties': {'pin': pin}}


def tick(nid='tick'):
    return {'id': nid, 'type': 'thingstudio/timer', 'properties': {'intervalMs': 10000}}


def compile_flow(flow_json, board):
    with tempfile.NamedTemporaryFile('w', suffix='.flow.json', delete=False) as f:
        json.dump(flow_json, f, indent=2)
        path = f.name
    try:
        args = ['node', CLI, '--custom-nodes', SET_DIR, path]
        if board:
            args[2:2] = ['--board', board]
        return subprocess.run(args, capture_output=True, text=True)
    finally:
        os.remove(path)


results = []


def check(name, flow_json, want_ok, want=None, board=CAM):
    r = compile_flow(flow_json, board)
    out = r.stdout + r.stderr
    ok = (r.returncode == 0) == want_ok and (want is None or want in out)
    if not ok:
        print('FAIL %s (rc=%d, wanted ok=%s%s):\n%s' % (name, r.returncode, want_ok,
                                                        ', wanted %r' % want if want else '', out))
    results.append(ok)


base = flow('snap', [http_in(), snap(), reply()], [('req', 0, 'snap', 0), ('snap', 0, 'reply', 0)])


def with_nodes(extra_nodes, extra_edges=()):
    f = json.loads(json.dumps(base))
    f['nodes'] += extra_nodes
    f['edges'] += [list(e) for e in extra_edges]
    for i, n in enumerate(f['nodes']):
        f['layout'][n['id']] = {'pos': [200 * i, 0]}
    return f


# the example's shape compiles clean
check('ok', base, True)
# every frame size in the descriptor is accepted
for size in ('QQVGA', 'QVGA', 'CIF', 'VGA', 'SVGA', 'XGA', 'HD', 'SXGA', 'UXGA'):
    f = json.loads(json.dumps(base))
    f['nodes'][1]['properties']['frameSize'] = size
    check('size-' + size, f, True)
# another board, and no board at all: the hook's named error
check('other-board', base, False, 'needs a board with a camera (AI Thinker ESP32-CAM), but the flow is for CYD',
      board='board:cyd')
check('no-board', base, False, 'needs a board with a camera (AI Thinker ESP32-CAM), but no board is chosen',
      board=None)
# a second snapshot node: one camera, one node
check('two-nodes', with_nodes([tick(), snap('snap2')], [('tick', 0, 'snap2', 0)]), False,
      'the board has one camera, and node')
# the camera's pins are claimed: a gpio out on the camera clock (GPIO 0) is refused
check('claim-xclk', with_nodes([tick(), gpio_out('led0', 0)], [('tick', 0, 'led0', 0)]), False, 'GPIO 0')
# the flash LED pin is free without flash, claimed with it
check('gpio4-free', with_nodes([tick(), gpio_out('led4', 4)], [('tick', 0, 'led4', 0)]), True)
f = with_nodes([tick(), gpio_out('led4', 4)], [('tick', 0, 'led4', 0)])
f['nodes'][1]['properties']['flash'] = True
check('gpio4-flash', f, False, 'GPIO 4')
# an unwired output is a warning, not an error
check('unwired', flow('unwired', [tick(), snap()], [('tick', 0, 'snap', 0)]), True,
      'sends its snapshots nowhere: wire its output to something')
# the shipped example flow compiles clean, layout included
example = os.path.join(SET_DIR, 'esp32-cam', 'examples', 'snapshot-http.flow.json')
r = subprocess.run(['node', CLI, '--board', CAM, '--custom-nodes', SET_DIR, '--layout', '--strict', example],
                   capture_output=True, text=True)
if r.returncode != 0:
    print('FAIL example snapshot-http:\n%s' % (r.stdout + r.stderr))
results.append(r.returncode == 0)

print('esp32-cam compile: %d cases, %s' % (len(results), 'all pass' if all(results) else 'FAILURES'))
sys.exit(0 if all(results) else 1)
