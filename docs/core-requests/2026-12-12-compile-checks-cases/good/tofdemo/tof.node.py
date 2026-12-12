# Stand-in distance node for the compile-check cases (see ../../README.md). Every rule in the user guide
# that the cases break is kept here: runtime.shared bus, await between polls, a limit on the wait, None for no
# reading, topic set. It is not a real VL53L0X driver.

import machine
import asyncio
import tofhelp

_bus = int(properties['bus'])
_scl = properties['scl']
_sda = properties['sda']
_i2c = runtime.shared('i2c', _bus, (_scl, _sda, 400000),
                      lambda: machine.I2C(_bus, scl=machine.Pin(_scl), sda=machine.Pin(_sda), freq=400000))
_addr = 0x29

async def emit(properties):
    _i2c.writeto_mem(_addr, 0x00, b'\x01')
    for _ in range(20):
        await asyncio.sleep_ms(5)
        if _i2c.readfrom_mem(_addr, 0x13, 1)[0] & 0x07:
            break
    else:
        return None
    mm = tofhelp.to_mm(_i2c.readfrom_mem(_addr, 0x1E, 2))
    if mm >= 8190:
        return None
    return {'payload': mm, 'topic': ''}
