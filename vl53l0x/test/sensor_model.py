# The simulated VL53L0X the tests run the driver against: tools/reference/reference.cpp in Python. Change the two
# together. Registers are keyed by (page, register), page being the last value written to 0xFF (0xFF itself is page
# 0); multi-byte transfers step the register. Three registers act:
#  - writing page 0 register 0x00 (SYSRANGE_START) with bit 0 set stores it with bit 0 clear and sets page 0
#    register 0x13 (RESULT_INTERRUPT_STATUS) to 0x07: the measurement is done at once;
#  - writing page 0 register 0x0B (SYSTEM_INTERRUPT_CLEAR) with bit 0 set clears 0x13;
#  - reading page 7 register 0x83 while it holds 0x00 sets it to 0x10 first: the SPAD info is ready at once.
# It stands in for machine.I2C with the two calls the driver uses, readfrom_mem and writeto_mem, as MicroPython's
# machine.I2C documents them. Options make it fail: `absent` raises OSError (ENODEV, 19) on every transfer, as a bus
# with nothing at the address does; `stuck` never sets 0x13, a sensor that never finishes; `model_id` changes the
# chip's id.


class SensorModel:
    def __init__(self, absent=False, stuck=False, model_id=0xEE, distance_mm=300, range_status=0x58):
        self.absent = absent
        self.stuck = stuck
        self.page = 0
        self.regs = {}
        self.regs[(0, 0xC0)] = model_id
        self.regs[(1, 0x91)] = 0x3C
        self.regs[(7, 0x92)] = 0x89
        for i, v in enumerate((0x0F, 0xF8, 0xAA, 0x55, 0xFF, 0x3C)):
            self.regs[(0, 0xB0 + i)] = v
        self.regs[(0, 0x84)] = 0x11
        self.regs[(0, 0x14)] = range_status
        self.regs[(0, 0x1E)] = (distance_mm >> 8) & 0xFF
        self.regs[(0, 0x1F)] = distance_mm & 0xFF
        self.transfers = 0

    def _key(self, reg):
        return (0, 0xFF) if reg == 0xFF else (self.page, reg)

    def _store(self, reg, value):
        if reg == 0xFF:
            self.regs[(0, 0xFF)] = value
            self.page = value
        elif self.page == 0 and reg == 0x00 and value & 1:
            self.regs[(0, 0x00)] = value & ~1
            if not self.stuck:
                self.regs[(0, 0x13)] = 0x07
        elif self.page == 0 and reg == 0x0B and value & 1:
            self.regs[(0, 0x0B)] = value
            self.regs[(0, 0x13)] = 0x00
        else:
            self.regs[self._key(reg)] = value

    def _fetch(self, reg):
        if self.page == 7 and reg == 0x83 and self.regs.get((7, 0x83), 0) == 0:
            self.regs[(7, 0x83)] = 0x10
        return self.regs.get(self._key(reg), 0)

    def _check(self, addr):
        self.transfers += 1
        if self.absent or addr != 0x29:
            raise OSError(19)

    def writeto_mem(self, addr, reg, data):
        self._check(addr)
        for i, b in enumerate(data):
            self._store(reg + i, b)

    def readfrom_mem(self, addr, reg, n):
        self._check(addr)
        return bytes(self._fetch(reg + i) for i in range(n))

    def dump(self):
        """The registers as sorted [page, register, value] lists, the shape of reference.json."""
        return sorted([k[0], k[1], v] for k, v in self.regs.items())
