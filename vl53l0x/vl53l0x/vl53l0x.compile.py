# vl53l0x: the compile hook (user guide, Writing custom nodes, "Compile time: <name>.compile.py").
#
# Refuses a node with no I2C bus, a bus without its pins, and a second vl53l0x on the same bus (every VL53L0X
# answers at 0x29 until it's told otherwise, and this node doesn't do that). Claims the bus's two pins, so another
# node can't take them. Warns when the output goes nowhere.
#
# The pin check and the claims are here because, at the pinned ThingStudio, a bus that only custom nodes use gets
# neither from the compiler, while a bus a built-in I2C node uses gets both (docs/core-requests/
# 2026-12-13-i2c-bus-for-custom-nodes.md in the ThingStudioExtras repository). The claim's wording matches the
# compiler's own, so a built-in node on the same bus doesn't clash with it.

def compile(ctx, properties):
    cfg_id = properties.get('i2cConfigId') or ''
    if not cfg_id:
        return {'errors': ['vl53l0x has no I2C bus. Pick one, or add one with +.']}

    bus = (ctx.get('referencedConfigs') or {}).get(cfg_id) or {}
    bus_no = bus.get('bus')
    for pin in ('scl', 'sda'):
        if not isinstance(bus.get(pin), int):
            return {'errors': ['I2C bus %s has no %s pin set -- set it in the bus settings' % (bus_no, pin.upper())]}

    me = ctx['node']['id']
    same_bus = [n['id'] for n in (ctx.get('nodesOfType') or [])
                if n['id'] != me and (n.get('properties') or {}).get('i2cConfigId') == cfg_id]
    if same_bus:
        return {'errors': ['node %s is already a vl53l0x on I2C bus %s: every VL53L0X answers at 0x29, so a bus '
                           'takes one -- put the other sensor on a second I2C bus' % (', '.join(same_bus), bus_no)]}

    claims = [{'resource': 'GPIO %d' % bus[pin], 'use': 'I2C bus %s %s' % (bus_no, pin.upper())}
              for pin in ('scl', 'sda')]
    warnings = []
    if not ctx['node']['wired']['outputs'][0]:
        warnings.append('sends its readings nowhere: wire its output to something')
    return {'claims': claims, 'warnings': warnings}
