# ld2410c: the compile hook (user guide, Writing custom nodes, "Compile time: <name>.compile.py").
#
# Refuses a node with no UART, a UART without its pins or that the board can't use, a UART shared with anything else,
# and settings the sensor doesn't take. Claims the UART's two pins. Turns the settings into `want`, which the node's
# Python gives the sensor; with "leave them as they are" there is no `want`.
#
# The UART checks and the claims are here because the compiler makes them only for a UART a built-in node uses
# (docs/core-requests/2026-12-24-uart-for-custom-nodes.md in the ThingStudioExtras repository). The claims are worded
# as the compiler's own.

UART = 'thingstudio/config/uart'
BAUD = 256000


def whole(value):
    return int(value) if isinstance(value, (int, float)) and not isinstance(value, bool) and value == int(value) \
        else None


def sensitivities(text, first, label, errors):
    """[whole numbers], None for a blank field, one per gate from `first` to 8."""
    text = str(text or '').strip()
    if not text:
        return None
    parts = [p.strip() for p in text.split(',')]
    count = 9 - first
    if len(parts) != count or not all(p.isdigit() and int(p) <= 100 for p in parts):
        errors.append('%s must be %d whole numbers from 0 to 100 with commas between, for gates %d to 8, got "%s"'
                      % (label, count, first, text))
        return None
    return [int(p) for p in parts]


def users(ctx, cfg_id):
    """The ids of the other nodes in the flow that hold the config `cfg_id`."""
    me = ctx['node']['id']
    return [n['id'] for n in ctx['flow']['nodes']
            if n['id'] != me and cfg_id in [v for v in (n.get('properties') or {}).values() if isinstance(v, str)]]


def compile(ctx, properties):
    errors, warnings = [], []
    cfg_id = properties.get('uartConfigId') or ''
    if not cfg_id:
        return {'errors': ['ld2410c has no UART. Pick one, or add one with +.']}
    uart = (ctx.get('referencedConfigs') or {}).get(cfg_id) or {}
    num = uart.get('bus', 1)

    for pin in ('tx', 'rx'):
        if not isinstance(uart.get(pin), int):
            errors.append('UART %s has no %s pin set -- set it in the UART settings' % (num, pin.upper()))
    if not errors and uart['tx'] == uart['rx']:
        errors.append('UART %s has TX and RX both on GPIO %d -- they need a pin each' % (num, uart['tx']))

    target = ctx.get('target') or {}
    chip = target.get('processorId') or ''
    if chip.startswith('esp32') and num == 0:
        errors.append("UART 0 can't be used on %s: it carries the link to ThingStudio -- use UART 1"
                      % target.get('label'))
    if chip in ('stm32f405', 'nrf52840'):
        errors.append('%s has no UART a flow can use yet' % target.get('label'))

    if (str(uart.get('bits') or 8), uart.get('parity') or 'none', str(uart.get('stop') or 1)) != ('8', 'none', '1'):
        errors.append('UART %s must have 8 data bits, no parity and 1 stop bit: the LD2410C has no other setting' % num)
    if [p for p in ('rts', 'cts') if uart.get(p) not in (None, '')]:
        errors.append('UART %s has an RTS or CTS pin set -- leave both blank: the LD2410C has neither' % num)
    baud = uart.get('baudrate') or 9600
    if baud != BAUD:
        warnings.append('UART %s is set to %s baud, and an LD2410C uses 256000 unless you have changed it in the '
                        'sensor' % (num, baud))

    shared = users(ctx, cfg_id)
    if shared:
        errors.append('UART %s is also used by node %s: the sensor needs a UART to itself' % (num, ', '.join(shared)))
    for c in ctx['flow']['configs']:
        if c['type'] == UART and c['id'] != cfg_id and (c.get('properties') or {}).get('bus', 1) == num \
                and users(ctx, c['id']):
            errors.append('two UART settings both say UART %s, and node %s uses the other -- give one of them another '
                          'UART' % (num, ', '.join(users(ctx, c['id']))))

    want = None
    if properties.get('settings') == 'set':
        want = {}
        for key, label, low, high in (('movingGate', 'furthest moving gate', 2, 8),
                                      ('stillGate', 'furthest still gate', 2, 8),
                                      ('holdS', 'hold time', 0, 65535)):
            value = whole(properties.get(key))
            if value is None or not low <= value <= high:
                errors.append('%s must be a whole number from %d to %d, got %s' % (label, low, high,
                                                                                  properties.get(key)))
            want[key] = value
        want['movingSensitivity'] = sensitivities(properties.get('movingSensitivity'), 0, 'moving sensitivity', errors)
        want['stillSensitivity'] = sensitivities(properties.get('stillSensitivity'), 2, 'still sensitivity', errors)
    if properties.get('send') == 'interval':
        every = whole(properties.get('everyMs'))
        if every is None or not 100 <= every <= 3600000:
            errors.append('every (ms) must be a whole number from 100 to 3600000, got %s' % properties.get('everyMs'))

    if errors:
        return {'errors': errors, 'warnings': warnings}
    if not ctx['node']['wired']['outputs'][0]:
        warnings.append('sends its readings nowhere: wire its output to something')
    return {'properties': {'want': want} if want else {}, 'warnings': warnings,
            'claims': [{'resource': 'GPIO %d' % uart[pin], 'use': 'UART %s %s' % (num, pin.upper())}
                       for pin in ('tx', 'rx')]}
