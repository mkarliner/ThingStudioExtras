# ld2410c.py -- the serial protocol of Hi-Link's HLK-LD2410C 24 GHz presence radar, for ThingStudio.
#
# Written from Hi-Link's "HLK-LD2410C Serial Communication Protocol" V1.07; docs/SPEC.md in the set has the parts used.
# Every number is little-endian. Two kinds of frame share the wire:
#   command and answer   FD FC FB FA  length(2)  word(2) ...  04 03 02 01
#   report, about 10/s   F4 F3 F2 F1  length(2)  type AA ... 55 00  F8 F7 F6 F5
#
# The top half is plain functions and a frame splitter, with no hardware. LD2410C, below, talks to a sensor over
# anything with any(), read(n) and write(bytes), and never blocks: every wait is a fixed number of short sleeps.

import asyncio

COMMAND_HEAD = b'\xfd\xfc\xfb\xfa'
COMMAND_TAIL = b'\x04\x03\x02\x01'
REPORT_HEAD = b'\xf4\xf3\xf2\xf1'
REPORT_TAIL = b'\xf8\xf7\xf6\xf5'
LONGEST = 64        # bytes between a frame's length and its tail; the longest the sensor sends is 35

OPEN, CLOSE = 0x00FF, 0x00FE
SET_GATES, READ_SETTINGS, ENGINEERING, SET_SENSITIVITY = 0x0060, 0x0061, 0x0062, 0x0064
READ_FIRMWARE, READ_RESOLUTION = 0x00A0, 0x00AB

GATES = 9           # 0 to 8
STATES = ('none', 'moving', 'still', 'both')

POLL_MS = 10
ANSWER_MS = 500     # how long a command waits for its answer
OPEN_TRIES = 4      # the sensor takes about a second to start
SILENT_MS = 2000    # reports come about ten a second


class SensorError(Exception):
    """step names what was being done, detail says what went wrong."""

    def __init__(self, step, detail):
        super().__init__('%s: %s' % (step, detail))
        self.step = step
        self.detail = detail


def _u16(data, at):
    return data[at] | data[at + 1] << 8


def command(word, value=b''):
    return COMMAND_HEAD + (len(value) + 2).to_bytes(2, 'little') + word.to_bytes(2, 'little') + value + COMMAND_TAIL


def fields(*values):
    """The value of a command that takes numbered 4-byte fields: 0, 1, 2 ..."""
    return b''.join([i.to_bytes(2, 'little') + v.to_bytes(4, 'little') for i, v in enumerate(values)])


class Frames:
    """Splits the bytes from the sensor into frames, and finds its place again after lost or damaged bytes."""

    def __init__(self):
        self._buf = b''

    def feed(self, data):
        self._buf += data

    def next(self):
        """('answer' or 'report', the bytes inside the frame), or None until a whole frame has arrived."""
        while True:
            buf = self._buf
            starts = [i for i in (buf.find(COMMAND_HEAD), buf.find(REPORT_HEAD)) if i >= 0]
            if not starts:
                self._buf = buf[-3:]        # may be the first bytes of a header
                return None
            start = min(starts)
            answer = buf[start] == COMMAND_HEAD[0]
            if len(buf) < start + 6:
                self._buf = buf[start:]
                return None
            size = _u16(buf, start + 4)
            end = start + 6 + size
            if size <= LONGEST and len(buf) < end + 4:
                self._buf = buf[start:]
                return None
            if buf[end:end + 4] != (COMMAND_TAIL if answer else REPORT_TAIL):
                self._buf = buf[start + 1:]
                continue
            self._buf = buf[end + 4:]
            return 'answer' if answer else 'report', buf[start + 6:end]


def parse_report(data):
    """A report as a dict, or None if it isn't one. 'gates' is None in a basic report, which has no gate energies."""
    if len(data) < 13 or data[0] not in (1, 2) or data[1] != 0xAA or data[-2] != 0x55:
        return None
    report = {
        'state': data[2],
        'movingDistance': _u16(data, 3), 'movingEnergy': data[5],
        'stillDistance': _u16(data, 6), 'stillEnergy': data[8],
        'distance': _u16(data, 9),
        'gates': None,
    }
    if data[0] == 2:
        return report
    rest = data[13:-2]
    # Always nine gates of each kind in the sensor's usual 35-byte report, whatever the furthest gates are set to.
    # Any other length has as many as the report's own two counts say.
    moving, still = (GATES, GATES) if len(rest) == 2 * GATES + 2 else (data[11] + 1, data[12] + 1)
    if len(rest) < moving + still:
        return None
    report['gates'] = (list(rest[:moving]), list(rest[moving:moving + still]))
    extra = rest[moving + still:]
    report['light'] = extra[0] if len(extra) > 0 else None
    report['out'] = extra[1] == 1 if len(extra) > 1 else None
    return report


def parse_firmware(data):
    """'1.02.22062416' from the answer to READ_FIRMWARE, after its status."""
    if len(data) < 8:
        raise ValueError('%d bytes' % len(data))
    return '%d.%02x.%02x%02x%02x%02x' % (data[3], data[2], data[7], data[6], data[5], data[4])


def parse_settings(data):
    """The answer to READ_SETTINGS, after its status."""
    if len(data) < 4 or data[0] != 0xAA or len(data) < 4 + 2 * (data[1] + 1) + 2:
        raise ValueError('%d bytes' % len(data))
    gates = data[1] + 1
    return {
        'movingGate': data[2], 'stillGate': data[3],
        'movingSensitivity': list(data[4:4 + gates]),
        'stillSensitivity': list(data[4 + gates:4 + 2 * gates]),
        'holdS': _u16(data, 4 + 2 * gates),
    }


def writes(now, want):
    """The commands that turn the settings `now` into `want`, as (word, value), and only for what differs: the sensor
    keeps its settings in flash. A sensitivity list in `want` that is None is left as it is. The sensor doesn't let the
    still sensitivity of gates 0 and 1 be set, so `want` has seven of those, for gates 2 to 8."""
    out = []
    ends = ('movingGate', 'stillGate', 'holdS')
    if [now[k] for k in ends] != [want[k] for k in ends]:
        out.append((SET_GATES, fields(*[want[k] for k in ends])))
    moving = want['movingSensitivity'] or now['movingSensitivity']
    still = now['stillSensitivity'][:2] + (want['stillSensitivity'] or now['stillSensitivity'][2:])
    for gate in range(len(now['movingSensitivity'])):
        if (moving[gate], still[gate]) != (now['movingSensitivity'][gate], now['stillSensitivity'][gate]):
            out.append((SET_SENSITIVITY, fields(gate, moving[gate], still[gate])))
    return out


class LD2410C:
    def __init__(self, uart):
        self._uart = uart
        self._frames = Frames()
        self.settings = None

    def _next(self):
        n = self._uart.any()
        if n:
            self._frames.feed(self._uart.read(n) or b'')
        return self._frames.next()

    async def _ask(self, step, word, value=b''):
        """Send a command and return its answer, after the status. Reports that arrive meanwhile are dropped."""
        self._uart.write(command(word, value))
        reports = 0
        for _ in range(ANSWER_MS // POLL_MS):
            frame = self._next()
            while frame:
                kind, data = frame
                if kind == 'report':
                    reports += 1
                elif len(data) >= 4 and _u16(data, 0) == word | 0x0100:
                    if _u16(data, 2):
                        raise SensorError(step, 'the sensor refused it')
                    return data[4:]
                frame = self._next()
            await asyncio.sleep_ms(POLL_MS)
        raise SensorError('deaf' if step == 'open' and reports else step, 'no answer within %d ms' % ANSWER_MS)

    async def _read_settings(self):
        try:
            return parse_settings(await self._ask('read settings', READ_SETTINGS))
        except ValueError as e:
            raise SensorError('read settings', 'an answer of %s' % e)

    async def start(self, want=None):
        """Read what the sensor is and how it's set, change its settings to `want` if given, and turn on its
        engineering reports, which it forgets at every power-up."""
        for tries_left in range(OPEN_TRIES - 1, -1, -1):
            try:
                await self._ask('open', OPEN, b'\x01\x00')
                break
            except SensorError:
                if not tries_left:
                    raise
        try:
            firmware = parse_firmware(await self._ask('read firmware', READ_FIRMWARE))
        except ValueError as e:
            raise SensorError('read firmware', 'an answer of %s' % e)
        settings = await self._read_settings()
        resolution = await self._ask('read resolution', READ_RESOLUTION)
        if want:
            changes = writes(settings, want)
            for word, value in changes:
                await self._ask('write settings', word, value)
            if changes:
                settings = await self._read_settings()
                if writes(settings, want):
                    raise SensorError('kept', 'they read back different')
        await self._ask('engineering reports', ENGINEERING)
        await self._ask('close', CLOSE)
        settings['firmware'] = firmware
        settings['gateCm'] = 20 if resolution[:1] == b'\x01' else 75
        self.settings = settings

    async def report(self):
        """The next engineering report."""
        basic = 0
        for _ in range(SILENT_MS // POLL_MS):
            frame = self._next()
            while frame:
                kind, data = frame
                report = parse_report(data) if kind == 'report' else None
                if report and report['gates']:
                    return report
                if report:
                    basic += 1
                    if basic == 5:
                        raise SensorError('restarted', '5 basic reports in a row')
                frame = self._next()
            await asyncio.sleep_ms(POLL_MS)
        raise SensorError('report', 'none for %d s' % (SILENT_MS // 1000))
