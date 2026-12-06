# camera snapshot: the compile hook (user guide, custom-nodes, "Compile time: <name>.compile.py").
#
# The camera's wiring is fixed by the board, not chosen by the user, so the pins live here, keyed by the board id
# the flow is compiled for (ctx["target"]). The hook refuses any other board, refuses a second snapshot node (the
# board has one camera), hands the pins to the node's Python as properties, and claims every pin the camera uses
# so that another node in the flow can't quietly take one.
#
# The pins are the camera pins labelled in each board's definition (thingstudio-compile --board-info <board>).

BOARDS = {
    'ai-thinker-esp32-cam': {
        'name': 'AI Thinker ESP32-CAM',
        'data': [5, 18, 19, 21, 36, 39, 34, 35],    # CAM_D0 .. CAM_D7
        'pclk': 22,
        'vsync': 25,
        'href': 23,
        'sda': 26,
        'scl': 27,
        'xclk': 0,
        'xclkFreq': 20000000,                       # the OV2640's 20 MHz
        'powerdown': 32,
        'reset': -1,                                # not wired on this board
        'flashLed': 4,                              # FLASH_LED
    },
}


def _supported():
    return ', '.join(b['name'] for b in BOARDS.values())


def compile(ctx, properties):
    target = ctx.get('target')
    board_id = (target or {}).get('boardId')
    cam = BOARDS.get(board_id)
    if cam is None:
        if target is None:
            got = 'no board is chosen'
        else:
            got = 'the flow is for %s' % (target.get('label') or board_id or 'another board')
        return {'errors': ['needs a board with a camera (%s), but %s -- pick the board in the editor, '
                           'or pass --board to thingstudio-compile' % (_supported(), got)]}

    others = [n['id'] for n in (ctx.get('nodesOfType') or []) if n['id'] != ctx['node']['id']]
    if others:
        return {'errors': ['the board has one camera, and node %s is already a camera snapshot -- '
                           'use one camera snapshot node and wire every trigger into it' % ', '.join(others)]}

    pins = cam['data'] + [cam['pclk'], cam['vsync'], cam['href'], cam['sda'], cam['scl'], cam['xclk'],
                          cam['powerdown'], cam['reset']]
    claims = [{'resource': 'GPIO %d' % p, 'use': 'camera'} for p in pins if p >= 0]
    if properties.get('flash'):
        claims.append({'resource': 'GPIO %d' % cam['flashLed'], 'use': 'camera flash LED'})

    warnings = []
    if not ctx['node']['wired']['outputs'][0]:
        warnings.append('sends its snapshots nowhere: wire its output to something')

    return {'properties': {'cam': cam}, 'claims': claims, 'warnings': warnings}
