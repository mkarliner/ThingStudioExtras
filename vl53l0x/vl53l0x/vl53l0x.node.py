# vl53l0x: one distance reading per interval from a VL53L0X on the flow's I2C bus.
#
# Each emit() is one path through named steps (the driver is lib/vl53l0x.py):
#   start   check the chip and set it up for the profile   (the first emit, and the one after any failure)
#   range   one single-shot measurement                    (every emit)
# A failure reports the status dot, prints one line to the console when it changes, and sends nothing; the next
# interval starts again from 'start', so a sensor plugged in or fixed later is picked up (as bme280 does).
# A reading the sensor marks as no valid distance sends nothing, with the dot staying connected. A valid reading
# has the offset property taken off, and is never below 0.

import machine
import vl53l0x

# The bus, from the flow's I2C bus config. runtime.shared builds it once and every node on the bus gets the same
# object; settings that differ from another node's stop the flow, naming both (Writing custom nodes, "Pins and
# buses"). The guide doesn't give the settings the built-in I2C nodes use: (scl, sda, freq) is what a flow with a
# bme280 shows (thingstudio-compile --out). See the set's docs/how-it-works.md, "Design decisions".
_bus = properties['i2cConfigId']
_bus_no = int(_bus['bus'])
_i2c = runtime.shared('i2c', _bus_no, (_bus['scl'], _bus['sda'], _bus['freq']),
                      lambda: machine.I2C(_bus_no, scl=machine.Pin(_bus['scl']), sda=machine.Pin(_bus['sda']),
                                          freq=_bus['freq']))
_id = properties['nodeId']
_profile = properties['profile']
_offset = int(properties['offsetMm'])
_state = {'sensor': None, 'said': None}


def _report(status, line):
    # The dot and the console change only when the news does: a sensor that stays unplugged prints one line.
    if _state['said'] != (status, line):
        _state['said'] = (status, line)
        runtime.report_status(_id, status)
        if line:
            print(line)


def _fail(e):
    if isinstance(e, vl53l0x.SensorError):
        if e.step == 'id':
            return 'error', ("vl53l0x: the chip at 0x29 on I2C bus %d isn't a VL53L0X (%s, expected 0xEE) -- "
                             "a VL53L1X or VL6180X needs a different node" % (_bus_no, e.detail))
        if e.step == 'range':
            return 'error', ("vl53l0x: no measurement from the sensor on I2C bus %d (%s) -- it will be set up "
                             "again at the next interval; if this repeats, power-cycle the sensor" % (_bus_no, e.detail))
        return 'error', ("vl53l0x: the sensor on I2C bus %d didn't finish its set-up (%s) -- power-cycle the "
                         "sensor; if it keeps failing, check its supply and wiring" % (_bus_no, e))
    return 'disconnected', ("vl53l0x: no reply at 0x29 on I2C bus %d (%s) -- check the wiring, the SCL and SDA "
                            "pins and the sensor's power" % (_bus_no, e))


async def emit(properties):
    sensor = _state['sensor']
    try:
        if sensor is None:
            sensor = vl53l0x.VL53L0X(_i2c)
            await sensor.start(_profile)
            _state['sensor'] = sensor
            _report('connected', None)
        mm = await sensor.read_mm()
    except (OSError, vl53l0x.SensorError) as e:
        _state['sensor'] = None
        _report(*_fail(e))
        return None
    if mm is None:
        return None
    return {'payload': max(0, mm - _offset), 'topic': ''}
