# ld2410c/test/sensor_model.py -- a simulated HLK-LD2410C behind a UART, on a simulated clock.
#
# It does what docs/SPEC.md says a sensor does, and no more: a report every 100 ms, basic until engineering reports
# are turned on; silence and answers between open and close; settings that outlive a power cycle, and engineering
# reports that don't. Faults are attributes a test sets. It shows that the node follows the protocol as written down,
# not how a real sensor behaves.

HEAD, TAIL = b'\xfd\xfc\xfb\xfa', b'\x04\x03\x02\x01'


def u16(n):
    return n.to_bytes(2, 'little')


class Clock:
    now = 0


class SensorModel:
    def __init__(self):
        self.moving_gate, self.still_gate, self.hold = 8, 8, 5
        self.moving = [50, 50, 40, 30, 20, 15, 15, 15, 15]
        self.still = [0, 0, 40, 40, 30, 30, 20, 20, 20]
        self.resolution = 0
        self.state = 0
        self.distances = (120, 150, 120)    # moving, still, detection: left over when there's no such target
        self.absent = False                 # nothing on the wire
        self.deaf = False                   # sends, but hears nothing
        self.ignores = ()                   # command words it doesn't answer
        self.refuses = ()                   # command words it answers with status 1
        self.forgets = False                # says yes to a write and doesn't keep it
        self.silent_until = 0
        self.writes = []                    # (word, value) of each command that changes flash
        self.commands = []
        self._out = b''
        self._next_report = 0
        self.power_cycle()

    def power_cycle(self):
        self.engineering = False
        self.open = False

    def report(self):
        m, s, d = self.distances
        basic = bytes([self.state]) + u16(m) + bytes([40 if self.state & 1 else 3]) + u16(s) + \
            bytes([55 if self.state & 2 else 4]) + u16(d)
        if self.engineering:
            data = b'\x01\xaa' + basic + bytes([self.moving_gate, self.still_gate]) + bytes(range(10, 19)) + \
                bytes(range(20, 29)) + bytes([90, 1 if self.state else 0])
        else:
            data = b'\x02\xaa' + basic
        data += b'\x55\x00'
        return b'\xf4\xf3\xf2\xf1' + u16(len(data)) + data + b'\xf8\xf7\xf6\xf5'

    # The UART, as MicroPython's machine.UART: any(), read(n), write(bytes).

    def any(self):
        while self._next_report <= Clock.now:
            if not (self.open or self.absent or Clock.now < self.silent_until):
                self._out += self.report()
            self._next_report += 100
        self._out = self._out[-512:]
        return len(self._out)

    def read(self, n):
        got, self._out = self._out[:n], self._out[n:]
        return got or None

    def write(self, data):
        if self.absent or self.deaf:
            return len(data)
        assert data[:4] == HEAD and data[-4:] == TAIL and data[4] | data[5] << 8 == len(data) - 10, data
        word, value = data[6] | data[7] << 8, data[8:-4]
        self.commands.append(word)
        if word in self.ignores or not (self.open or word == 0xFF):
            return len(data)
        status, answer = 0, b''
        if word in self.refuses:
            status = 1
        elif word == 0xFF:
            assert value == b'\x01\x00', value
            self.open = True
            answer = b'\x01\x00\x40\x00'
        elif word == 0xFE:
            self.open = False
        elif word == 0xA0:
            answer = b'\x00\x01\x02\x01\x16\x24\x06\x22'
        elif word == 0xAB:
            answer = u16(self.resolution)
        elif word == 0x61:
            answer = bytes([0xAA, 8, self.moving_gate, self.still_gate] + self.moving + self.still) + u16(self.hold)
        elif word == 0x62:
            self.engineering = True
        elif word in (0x60, 0x64):
            assert len(value) == 18 and [value[i] for i in (0, 6, 12)] == [0, 1, 2], value
            a, b, c = [int.from_bytes(value[i:i + 4], 'little') for i in (2, 8, 14)]
            self.writes.append((word, (a, b, c)))
            if self.forgets:
                pass
            elif word == 0x60:
                self.moving_gate, self.still_gate, self.hold = a, b, c
            else:
                self.moving[a] = b
                if a >= 2:
                    self.still[a] = c
        else:
            raise AssertionError('unexpected command 0x%02X' % word)
        body = u16(word | 0x100) + u16(status) + answer
        self._out += HEAD + u16(len(body)) + body + TAIL
        return len(data)
