# VL53L0X time-of-flight distance sensor: a non-blocking MicroPython driver for ThingStudio's vl53l0x node.
#
# Ported from Pololu's vl53l0x-arduino 1.3.1 (commit 9f3773cb48d4e4e844d689cfc529a06f96d1d264), MIT licence,
# Copyright (c) 2017-2022 Pololu Corporation, which is itself based on ST's VL53L0X API (STSW-IMG005),
# Copyright (c) 2016 STMicroelectronics International N.V., BSD 3-clause. Both licences, in full, are in
# LICENSE-vl53l0x-arduino.txt in this bundle. The register sequences are Pololu's, unchanged; what changed is how
# the driver waits.
#
# Changes from the Arduino library:
# - Every wait on the sensor is `await asyncio.sleep_ms()` with a limit, never a busy loop, so the rest of the board
#   keeps running (user guide, Writing custom nodes, "Don't block"). A wait that runs out raises SensorError naming
#   the step.
# - Bus errors are MicroPython's OSError, raised as they come, instead of Arduino's last_status.
# - The sensor is always set up for one of four range profiles (PROFILES), every setting written each time, so a
#   sensor that kept its settings through a soft reset ends up the same as one just powered up.
# - read_mm() is one single-shot measurement and returns None for "no valid distance".
# - The arithmetic is plain functions at the top, so it can be checked off the board (test/vectors_test.py).

import asyncio

ADDRESS = 0x29          # every VL53L0X answers here at power-up
MODEL_ID = 0xEE         # IDENTIFICATION_MODEL_ID of a VL53L0X
WAIT_MS = 500           # limit on each wait for the sensor during set-up
POLL_MS = 5             # how often a wait looks again

# Registers (Pololu's VL53L0X.h)
SYSRANGE_START = 0x00
SYSTEM_SEQUENCE_CONFIG = 0x01
SYSTEM_INTERRUPT_CONFIG_GPIO = 0x0A
SYSTEM_INTERRUPT_CLEAR = 0x0B
RESULT_INTERRUPT_STATUS = 0x13
RESULT_RANGE_STATUS = 0x14
MSRC_CONFIG_CONTROL = 0x60
FINAL_RANGE_CONFIG_MIN_COUNT_RATE_RTN_LIMIT = 0x44
PRE_RANGE_CONFIG_VALID_PHASE_LOW = 0x56
PRE_RANGE_CONFIG_VALID_PHASE_HIGH = 0x57
FINAL_RANGE_CONFIG_VALID_PHASE_LOW = 0x47
FINAL_RANGE_CONFIG_VALID_PHASE_HIGH = 0x48
PRE_RANGE_CONFIG_VCSEL_PERIOD = 0x50
PRE_RANGE_CONFIG_TIMEOUT_MACROP_HI = 0x51
FINAL_RANGE_CONFIG_VCSEL_PERIOD = 0x70
FINAL_RANGE_CONFIG_TIMEOUT_MACROP_HI = 0x71
MSRC_CONFIG_TIMEOUT_MACROP = 0x46
IDENTIFICATION_MODEL_ID = 0xC0
GLOBAL_CONFIG_VCSEL_WIDTH = 0x32
GLOBAL_CONFIG_SPAD_ENABLES_REF_0 = 0xB0
GLOBAL_CONFIG_REF_EN_START_SELECT = 0xB6
DYNAMIC_SPAD_NUM_REQUESTED_REF_SPAD = 0x4E
DYNAMIC_SPAD_REF_EN_START_OFFSET = 0x4F
VHV_CONFIG_PAD_SCL_SDA__EXTSUP_HV = 0x89
ALGO_PHASECAL_LIM = 0x30
ALGO_PHASECAL_CONFIG_TIMEOUT = 0x30
GPIO_HV_MUX_ACTIVE_HIGH = 0x84

# Range profiles: (signal rate limit in MCPS, pre-range VCSEL period, final-range VCSEL period, timing budget in us).
# The values are the ones in Pololu's Single.ino example for LONG_RANGE, HIGH_SPEED and HIGH_ACCURACY, and the
# sensor's own defaults for 'default'. The descriptor's select and the compile hook's table list the same four
# names; test/vectors_test.py checks that they agree.
PROFILES = {
    'default': (0.25, 14, 10, 33000),
    'long': (0.1, 18, 14, 33000),
    'accuracy': (0.25, 14, 10, 200000),
    'speed': (0.25, 14, 10, 20000),
}

RANGE_COMPLETE = 11     # the device range status of a valid measurement (ST API: VL53L0X_DEVICEERROR_RANGECOMPLETE)
OUT_OF_RANGE_MM = 8190  # 8190 and 8191 are what the sensor reports when it saw nothing

# The tuning table Pololu's init() writes, as (register, value) pairs: ST's DefaultTuningSettings.
TUNING = (
    (0xFF, 0x01), (0x00, 0x00), (0xFF, 0x00), (0x09, 0x00), (0x10, 0x00), (0x11, 0x00), (0x24, 0x01),
    (0x25, 0xFF), (0x75, 0x00), (0xFF, 0x01), (0x4E, 0x2C), (0x48, 0x00), (0x30, 0x20), (0xFF, 0x00),
    (0x30, 0x09), (0x54, 0x00), (0x31, 0x04), (0x32, 0x03), (0x40, 0x83), (0x46, 0x25), (0x60, 0x00),
    (0x27, 0x00), (0x50, 0x06), (0x51, 0x00), (0x52, 0x96), (0x56, 0x08), (0x57, 0x30), (0x61, 0x00),
    (0x62, 0x00), (0x64, 0x00), (0x65, 0x00), (0x66, 0xA0), (0xFF, 0x01), (0x22, 0x32), (0x47, 0x14),
    (0x49, 0xFF), (0x4A, 0x00), (0xFF, 0x00), (0x7A, 0x0A), (0x7B, 0x00), (0x78, 0x21), (0xFF, 0x01),
    (0x23, 0x34), (0x42, 0x00), (0x44, 0xFF), (0x45, 0x26), (0x46, 0x05), (0x40, 0x40), (0x0E, 0x06),
    (0x20, 0x1A), (0x43, 0x40), (0xFF, 0x00), (0x34, 0x03), (0x35, 0x44), (0xFF, 0x01), (0x31, 0x04),
    (0x4B, 0x09), (0x4C, 0x05), (0x4D, 0x04), (0xFF, 0x00), (0x44, 0x00), (0x45, 0x20), (0x47, 0x08),
    (0x48, 0x28), (0x67, 0x00), (0x70, 0x04), (0x71, 0x01), (0x72, 0xFE), (0x76, 0x00), (0x77, 0x00),
    (0xFF, 0x01), (0x0D, 0x01), (0xFF, 0x00), (0x80, 0x01), (0x01, 0xF8), (0xFF, 0x01), (0x8E, 0x01),
    (0x00, 0x01), (0xFF, 0x00), (0x80, 0x00),
)

# Per final-range VCSEL period: phase high, VCSEL width, phase-cal timeout, phase-cal limit (setVcselPulsePeriod).
FINAL_VCSEL = {8: (0x10, 0x02, 0x0C, 0x30), 10: (0x28, 0x03, 0x09, 0x20),
               12: (0x38, 0x03, 0x08, 0x20), 14: (0x48, 0x03, 0x07, 0x20)}
# Per pre-range VCSEL period: phase high.
PRE_VCSEL = {12: 0x18, 14: 0x30, 16: 0x40, 18: 0x50}

# Timing-budget overheads in us (getMeasurementTimingBudget)
START_OVERHEAD = 1910
END_OVERHEAD = 960
MSRC_OVERHEAD = 660
TCC_OVERHEAD = 590
DSS_OVERHEAD = 690
PRE_RANGE_OVERHEAD = 660
FINAL_RANGE_OVERHEAD = 550


class SensorError(Exception):
    """A step that the sensor didn't finish. step names it: 'id', 'spad', 'vhv', 'phase', 'profile' or 'range'."""

    def __init__(self, step, detail):
        super().__init__('%s: %s' % (step, detail))
        self.step = step
        self.detail = detail


# ---- arithmetic, as in the Arduino library (C integer widths kept with masks) ----

def decode_vcsel(reg):
    return ((reg + 1) << 1) & 0xFF


def encode_vcsel(period_pclks):
    return ((period_pclks >> 1) - 1) & 0xFF


def macro_period_ns(vcsel_period_pclks):
    return ((2304 * vcsel_period_pclks * 1655) + 500) // 1000


def decode_timeout(reg):
    return ((((reg & 0xFF) << ((reg & 0xFF00) >> 8)) & 0xFFFF) + 1) & 0xFFFF


def encode_timeout(mclks):
    if mclks <= 0:
        return 0
    ls = (mclks - 1) & 0xFFFFFFFF
    ms = 0
    while ls & 0xFFFFFF00:
        ls >>= 1
        ms += 1
    return ((ms << 8) | (ls & 0xFF)) & 0xFFFF


def mclks_to_us(mclks, vcsel_period_pclks):
    mp = macro_period_ns(vcsel_period_pclks)
    return ((((mclks * mp) & 0xFFFFFFFF) + 500) & 0xFFFFFFFF) // 1000


def us_to_mclks(us, vcsel_period_pclks):
    mp = macro_period_ns(vcsel_period_pclks)
    return ((((us * 1000) & 0xFFFFFFFF) + (mp // 2)) & 0xFFFFFFFF) // mp


def sequence_enables(seq):
    """SYSTEM_SEQUENCE_CONFIG as a dict of the five steps."""
    return {'tcc': (seq >> 4) & 1, 'dss': (seq >> 3) & 1, 'msrc': (seq >> 2) & 1,
            'pre_range': (seq >> 6) & 1, 'final_range': (seq >> 7) & 1}


def sequence_timeouts(en, pre_vcsel_reg, msrc_reg, pre_timeout_reg, final_vcsel_reg, final_timeout_reg):
    """getSequenceStepTimeouts, from the five register values."""
    pre_p = decode_vcsel(pre_vcsel_reg)
    msrc_mclks = msrc_reg + 1
    pre_mclks = decode_timeout(pre_timeout_reg)
    final_p = decode_vcsel(final_vcsel_reg)
    final_mclks = decode_timeout(final_timeout_reg)
    if en['pre_range']:
        final_mclks = (final_mclks - pre_mclks) & 0xFFFF
    return {'pre_range_vcsel_period_pclks': pre_p,
            'msrc_dss_tcc_mclks': msrc_mclks,
            'msrc_dss_tcc_us': mclks_to_us(msrc_mclks, pre_p),
            'pre_range_mclks': pre_mclks,
            'pre_range_us': mclks_to_us(pre_mclks, pre_p),
            'final_range_vcsel_period_pclks': final_p,
            'final_range_mclks': final_mclks,
            'final_range_us': mclks_to_us(final_mclks, final_p)}


def _used_budget_us(en, t):
    used = START_OVERHEAD + END_OVERHEAD
    if en['tcc']:
        used += t['msrc_dss_tcc_us'] + TCC_OVERHEAD
    if en['dss']:
        used += 2 * (t['msrc_dss_tcc_us'] + DSS_OVERHEAD)
    elif en['msrc']:
        used += t['msrc_dss_tcc_us'] + MSRC_OVERHEAD
    if en['pre_range']:
        used += t['pre_range_us'] + PRE_RANGE_OVERHEAD
    return used


def timing_budget_us(en, t):
    """getMeasurementTimingBudget: the budget the sensor's registers add up to."""
    used = _used_budget_us(en, t)
    if en['final_range']:
        used += t['final_range_us'] + FINAL_RANGE_OVERHEAD
    return used


def final_range_timeout_reg(budget_us, en, t):
    """setMeasurementTimingBudget: the FINAL_RANGE_CONFIG_TIMEOUT_MACROP value for budget_us, or None when the
    budget is too small for the other steps (or there's no final range step)."""
    if not en['final_range']:
        return None
    used = _used_budget_us(en, t) + FINAL_RANGE_OVERHEAD
    if used > budget_us:
        return None
    mclks = us_to_mclks(budget_us - used, t['final_range_vcsel_period_pclks'])
    if en['pre_range']:
        mclks += t['pre_range_mclks']
    return encode_timeout(mclks)


def ref_spad_map(spad_map, count, aperture):
    """init(): keep the first `count` reference SPADs enabled in the factory map, from SPAD 12 when they are
    aperture SPADs, and turn the rest off."""
    out = bytearray(spad_map)
    first = 12 if aperture else 0
    enabled = 0
    for i in range(48):
        if i < first or enabled == count:
            out[i // 8] &= ~(1 << (i % 8)) & 0xFF
        elif (out[i // 8] >> (i % 8)) & 1:
            enabled += 1
    return bytes(out)


def range_mm(status_byte, range_bytes):
    """A measurement's distance in mm, or None when the sensor reports no valid distance."""
    mm = (range_bytes[0] << 8) | range_bytes[1]
    if (status_byte & 0x78) >> 3 != RANGE_COMPLETE or mm >= OUT_OF_RANGE_MM:
        return None
    return mm


# ---- the sensor ----

class VL53L0X:
    """One sensor on an I2C bus (a machine.I2C). Nothing touches the bus until start()."""

    def __init__(self, i2c, address=ADDRESS):
        self._i2c = i2c
        self._addr = address
        self._stop = 0
        self.budget_us = 0

    # bus access: each either finishes within a few ms or raises OSError
    def _r(self, reg):
        return self._i2c.readfrom_mem(self._addr, reg, 1)[0]

    def _r16(self, reg):
        b = self._i2c.readfrom_mem(self._addr, reg, 2)
        return (b[0] << 8) | b[1]

    def _w(self, reg, value):
        self._i2c.writeto_mem(self._addr, reg, bytes((value & 0xFF,)))

    def _w16(self, reg, value):
        self._i2c.writeto_mem(self._addr, reg, bytes(((value >> 8) & 0xFF, value & 0xFF)))

    async def _until(self, step, ready, limit_ms):
        for _ in range(limit_ms // POLL_MS + 1):
            if ready():
                return
            await asyncio.sleep_ms(POLL_MS)
        raise SensorError(step, 'no answer within %d ms' % limit_ms)

    def model_id(self):
        return self._r(IDENTIFICATION_MODEL_ID)

    def _enables(self):
        return sequence_enables(self._r(SYSTEM_SEQUENCE_CONFIG))

    def _timeouts(self, en):
        return sequence_timeouts(en, self._r(PRE_RANGE_CONFIG_VCSEL_PERIOD), self._r(MSRC_CONFIG_TIMEOUT_MACROP),
                                 self._r16(PRE_RANGE_CONFIG_TIMEOUT_MACROP_HI),
                                 self._r(FINAL_RANGE_CONFIG_VCSEL_PERIOD),
                                 self._r16(FINAL_RANGE_CONFIG_TIMEOUT_MACROP_HI))

    def _set_budget(self, budget_us):
        en = self._enables()
        reg = final_range_timeout_reg(budget_us, en, self._timeouts(en))
        if reg is None:
            raise SensorError('profile', 'a timing budget of %d us is too short' % budget_us)
        self._w16(FINAL_RANGE_CONFIG_TIMEOUT_MACROP_HI, reg)
        self.budget_us = budget_us

    async def _ref_calibration(self, step, vhv_init_byte):
        self._w(SYSRANGE_START, 0x01 | vhv_init_byte)
        await self._until(step, lambda: self._r(RESULT_INTERRUPT_STATUS) & 0x07, WAIT_MS)
        self._w(SYSTEM_INTERRUPT_CLEAR, 0x01)
        self._w(SYSRANGE_START, 0x00)

    async def _spad_info(self):
        for reg, val in ((0x80, 0x01), (0xFF, 0x01), (0x00, 0x00), (0xFF, 0x06)):
            self._w(reg, val)
        self._w(0x83, self._r(0x83) | 0x04)
        for reg, val in ((0xFF, 0x07), (0x81, 0x01), (0x80, 0x01), (0x94, 0x6B), (0x83, 0x00)):
            self._w(reg, val)
        await self._until('spad', lambda: self._r(0x83) != 0x00, WAIT_MS)
        self._w(0x83, 0x01)
        tmp = self._r(0x92)
        self._w(0x81, 0x00)
        self._w(0xFF, 0x06)
        self._w(0x83, self._r(0x83) & ~0x04 & 0xFF)
        for reg, val in ((0xFF, 0x01), (0x00, 0x01), (0xFF, 0x00), (0x80, 0x00)):
            self._w(reg, val)
        return tmp & 0x7F, bool((tmp >> 7) & 1)

    async def _set_vcsel(self, pre_pclks, final_pclks):
        # setVcselPulsePeriod for the pre-range, then the final range. Pololu's version ends each call with a budget
        # write and a phase calibration; here start() does both once, after the last setting. Both periods are
        # written every time, so the result doesn't depend on the previous profile.
        en = self._enables()
        t = self._timeouts(en)
        self._w(PRE_RANGE_CONFIG_VALID_PHASE_HIGH, PRE_VCSEL[pre_pclks])
        self._w(PRE_RANGE_CONFIG_VALID_PHASE_LOW, 0x08)
        self._w(PRE_RANGE_CONFIG_VCSEL_PERIOD, encode_vcsel(pre_pclks))
        self._w16(PRE_RANGE_CONFIG_TIMEOUT_MACROP_HI, encode_timeout(us_to_mclks(t['pre_range_us'], pre_pclks) & 0xFFFF))
        msrc = us_to_mclks(t['msrc_dss_tcc_us'], pre_pclks) & 0xFFFF
        self._w(MSRC_CONFIG_TIMEOUT_MACROP, 255 if msrc > 256 else msrc - 1)

        en = self._enables()
        t = self._timeouts(en)
        high, width, cal_timeout, cal_lim = FINAL_VCSEL[final_pclks]
        self._w(FINAL_RANGE_CONFIG_VALID_PHASE_HIGH, high)
        self._w(FINAL_RANGE_CONFIG_VALID_PHASE_LOW, 0x08)
        self._w(GLOBAL_CONFIG_VCSEL_WIDTH, width)
        self._w(ALGO_PHASECAL_CONFIG_TIMEOUT, cal_timeout)
        self._w(0xFF, 0x01)
        self._w(ALGO_PHASECAL_LIM, cal_lim)
        self._w(0xFF, 0x00)
        self._w(FINAL_RANGE_CONFIG_VCSEL_PERIOD, encode_vcsel(final_pclks))
        mclks = us_to_mclks(t['final_range_us'], final_pclks) & 0xFFFF
        if en['pre_range']:
            mclks = (mclks + t['pre_range_mclks']) & 0xFFFF
        self._w16(FINAL_RANGE_CONFIG_TIMEOUT_MACROP_HI, encode_timeout(mclks))

    async def start(self, profile):
        """Pololu's init(true) (2.8 V I/O, as on breakout boards), then the profile's settings. Raises OSError for a
        bus error, SensorError for a step the sensor didn't finish."""
        limit, pre_pclks, final_pclks, budget_us = PROFILES[profile]

        found = self.model_id()
        if found != MODEL_ID:
            raise SensorError('id', 'model id 0x%02X' % found)

        self._w(VHV_CONFIG_PAD_SCL_SDA__EXTSUP_HV, self._r(VHV_CONFIG_PAD_SCL_SDA__EXTSUP_HV) | 0x01)
        for reg, val in ((0x88, 0x00), (0x80, 0x01), (0xFF, 0x01), (0x00, 0x00)):
            self._w(reg, val)
        self._stop = self._r(0x91)
        for reg, val in ((0x00, 0x01), (0xFF, 0x00), (0x80, 0x00)):
            self._w(reg, val)
        self._w(MSRC_CONFIG_CONTROL, self._r(MSRC_CONFIG_CONTROL) | 0x12)
        self._w16(FINAL_RANGE_CONFIG_MIN_COUNT_RATE_RTN_LIMIT, int(0.25 * (1 << 7)))
        self._w(SYSTEM_SEQUENCE_CONFIG, 0xFF)

        count, aperture = await self._spad_info()
        spads = self._i2c.readfrom_mem(self._addr, GLOBAL_CONFIG_SPAD_ENABLES_REF_0, 6)
        self._w(0xFF, 0x01)
        self._w(DYNAMIC_SPAD_REF_EN_START_OFFSET, 0x00)
        self._w(DYNAMIC_SPAD_NUM_REQUESTED_REF_SPAD, 0x2C)
        self._w(0xFF, 0x00)
        self._w(GLOBAL_CONFIG_REF_EN_START_SELECT, 0xB4)
        self._i2c.writeto_mem(self._addr, GLOBAL_CONFIG_SPAD_ENABLES_REF_0, ref_spad_map(spads, count, aperture))

        for reg, val in TUNING:
            self._w(reg, val)

        self._w(SYSTEM_INTERRUPT_CONFIG_GPIO, 0x04)
        self._w(GPIO_HV_MUX_ACTIVE_HIGH, self._r(GPIO_HV_MUX_ACTIVE_HIGH) & ~0x10 & 0xFF)
        self._w(SYSTEM_INTERRUPT_CLEAR, 0x01)

        # The profile, in the order of Pololu's Single.ino: signal rate limit, VCSEL periods, timing budget.
        self._w(SYSTEM_SEQUENCE_CONFIG, 0xE8)
        self._w16(FINAL_RANGE_CONFIG_MIN_COUNT_RATE_RTN_LIMIT, int(limit * (1 << 7)))
        await self._set_vcsel(pre_pclks, final_pclks)
        self._set_budget(budget_us)

        self._w(SYSTEM_SEQUENCE_CONFIG, 0x01)
        await self._ref_calibration('vhv', 0x40)
        self._w(SYSTEM_SEQUENCE_CONFIG, 0x02)
        await self._ref_calibration('phase', 0x00)
        self._w(SYSTEM_SEQUENCE_CONFIG, 0xE8)

    async def read_mm(self):
        """One single-shot measurement (readRangeSingleMillimeters): the distance in mm, or None when the sensor
        reports no valid distance. Waits the timing budget, then polls, up to WAIT_MS past the budget."""
        for reg, val in ((0x80, 0x01), (0xFF, 0x01), (0x00, 0x00), (0x91, self._stop), (0x00, 0x01),
                         (0xFF, 0x00), (0x80, 0x00)):
            self._w(reg, val)
        self._w(SYSRANGE_START, 0x01)
        budget_ms = self.budget_us // 1000
        await asyncio.sleep_ms(budget_ms)
        limit = WAIT_MS
        await self._until('range', lambda: not (self._r(SYSRANGE_START) & 0x01)
                          and self._r(RESULT_INTERRUPT_STATUS) & 0x07, limit)
        status = self._r(RESULT_RANGE_STATUS)
        raw = self._i2c.readfrom_mem(self._addr, RESULT_RANGE_STATUS + 10, 2)
        self._w(SYSTEM_INTERRUPT_CLEAR, 0x01)
        return range_mm(status, raw)
