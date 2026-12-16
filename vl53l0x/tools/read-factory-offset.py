# Print a VL53L0X's factory offset data. Runs on the board, not on the computer:
#
#   mpremote run vl53l0x/tools/read-factory-offset.py
#
# First unplug the board and plug it back in: the sensor keeps its registers through a board reset, and this must see
# what the chip loads by itself. Then, in ThingStudio: Connect, "Stop flow & open prompt", Disconnect. Without the
# stop, the runtime ignores Ctrl-C and mpremote fails with "could not enter raw repl". The script changes no setting
# that outlasts a power cycle.
#
# The register sequence is ST's VL53L0X_get_info_from_device (VL53L0X API, BSD 3-clause, Copyright (c) 2016
# STMicroelectronics International N.V.), as in github.com/adafruit/Adafruit_VL53L0X at 99a130ca. What the two
# figures mean, and what to do with them: docs/working-notes/factory-offset-scoping.md.

import time
from machine import I2C, Pin

ADDR = 0x29
SCL, SDA = 5, 4     # kitchen-sink board


def signed12(v):
    v &= 0x0FFF
    return v - 4096 if v > 2047 else v


def probe(i2c):
    """(offset register in mm, distance the factory measured at 400 mm or None, correction in mm from that)"""
    def rd(reg, n=1):
        return int.from_bytes(i2c.readfrom_mem(ADDR, reg, n), 'big')

    def wr(*pairs):
        for reg, val in pairs:
            i2c.writeto_mem(ADDR, reg, bytes((val,)))

    def nvm(index):
        wr((0x94, index), (0x83, 0x00))
        for _ in range(100):
            if rd(0x83):
                break
            time.sleep_ms(5)
        else:
            raise OSError('sensor: factory data not ready within 500 ms')
        wr((0x83, 0x01))
        return rd(0x90, 4)

    if rd(0xC0) != 0xEE:
        raise OSError('not a VL53L0X: model id 0x%02X' % rd(0xC0))
    reg_mm = signed12(rd(0x28, 2)) / 4
    wr((0x88, 0x00), (0x80, 0x01), (0xFF, 0x01), (0x00, 0x00), (0xFF, 0x06))
    wr((0x83, rd(0x83) | 0x04), (0xFF, 0x07), (0x81, 0x01), (0x80, 0x01))
    try:
        raw = ((nvm(0x75) & 0xFF) << 8) | (nvm(0x76) >> 24)
    finally:
        wr((0x81, 0x00), (0xFF, 0x06))
        wr((0x83, rd(0x83) & 0xFB), (0xFF, 0x01), (0x00, 0x01), (0xFF, 0x00), (0x80, 0x00))
    if raw == 0:
        return reg_mm, None, 0.0
    return reg_mm, raw / 16, 400 - raw / 16


if __name__ == '__main__':
    reg_mm, at_400, adjust = probe(I2C(0, scl=Pin(SCL), sda=Pin(SDA), freq=100000))
    print('offset register 0x28:        %.2f mm' % reg_mm)
    print('factory reading at 400 mm:   %s' % ('none stored' if at_400 is None else '%.2f mm' % at_400))
    print('correction that would add:   %.2f mm' % adjust)
