# nmea_fix: positions from NMEA 0183 lines, for the gps fix node. No imports and no hardware, so it runs anywhere.
#
# Format: u-blox 6 Receiver Description Including Protocol Specification V14 (GPS.G6-SW-12013), the NMEA chapters:
# the RMC and GGA messages, and the position fix flags.
#
# A receiver describes one instant (an epoch) in several sentences with the same UTC time. RMC has the date, speed and
# course; GGA has the altitude, satellites and HDOP. FixReader pairs the two by time and gives one fix per epoch.

BAD_LINES = 20     # this many lines in a row that aren't NMEA: report it
UNPAIRED = 60      # this many good sentences with no RMC and GGA pair: report it (a NEO-6M sends about 10 a second)
KNOT_KMH = 1.852


def fields(line):
    """The comma-separated fields of a sentence with a good checksum, or None."""
    line = line.strip()
    if len(line) < 9 or line[0] != '$' or line[-3] != '*':
        return None
    total = 0
    for c in line[1:-3]:
        total ^= ord(c)
    try:
        if int(line[-2:], 16) != total:
            return None
    except ValueError:
        return None
    return line[1:-3].split(',')


def degrees(text, hemisphere):
    """ddmm.mmmmm or dddmm.mmmmm as signed decimal degrees. In whole numbers until the last division: a board whose
    floats are single precision would lose metres if it added the minutes as floats."""
    whole, _, frac = text.partition('.')
    minutes = int(whole[-2:])
    if hemisphere not in ('N', 'S', 'E', 'W') or minutes > 59:
        raise ValueError(text)
    scale = 10 ** len(frac)
    units = (int(whole[:-2] or '0') * 60 + minutes) * scale + int(frac or '0')
    if units > (90 if hemisphere in 'NS' else 180) * 60 * scale:
        raise ValueError(text)
    value = units / (60 * scale)
    return -value if hemisphere in 'SW' else value


def number(text):
    return float(text) if text else None


def utc(date, time):
    """ddmmyy and hhmmss.ss as 2026-12-22T11:15:00Z, or None while the receiver doesn't know them."""
    if len(date) != 6 or len(time) < 6:
        return None
    frac = time[6:].rstrip('0')
    return '20%s-%s-%sT%s:%s:%s%sZ' % (date[4:6], date[2:4], date[0:2], time[0:2], time[2:4], time[4:6],
                                       frac if len(frac) > 1 else '')


def make_fix(rmc, gga):
    """The fix message for one epoch's RMC and GGA fields, or None when the receiver has no valid fix. Status V covers
    a dead-reckoned position outside the receiver's limits, which it still sends."""
    if rmc[2] != 'A' or gga[6] in ('', '0'):
        return None
    speed = number(rmc[7])
    return {
        'payload': {'lat': degrees(rmc[3], rmc[4]), 'lon': degrees(rmc[5], rmc[6])},
        'altitude': number(gga[9]),
        'speed': None if speed is None else speed * KNOT_KMH,
        'course': number(rmc[8]),
        'satellites': int(gga[7]) if gga[7] else None,
        'hdop': number(gga[8]),
        'quality': int(gga[6]),
        'time': utc(rmc[9], rmc[1]),
    }


class FixReader:
    """feed() it every line. problem is None, or what's wrong with what's arriving; heard is True once a good
    sentence has arrived."""

    def __init__(self):
        self.problem = None
        self.heard = False
        self._bad = 0
        self._good = 0                       # good sentences since the last pair
        self._pending = {}                   # 'RMC' and 'GGA' waiting for their partner
        self._seen = {'RMC': 0, 'GGA': 0}    # since the last pair
        self._has_fix = None

    def feed(self, line):
        """(fix, has_fix) from one line: fix is a message when the line completes a fix, has_fix is True or False
        when the fix is gained or lost (and once at the start). Each is None otherwise."""
        if not line.strip():
            return None, None
        f = fields(line)
        kind = f[0][-3:] if f and len(f[0]) == 5 and f[0][0] != 'P' else None
        if f is None or (kind == 'RMC' and len(f) < 10) or (kind == 'GGA' and len(f) < 10):
            return self._noise()
        self.heard = True
        self._bad = 0
        self._good += 1
        if self.problem and self._good < UNPAIRED:
            self.problem = None              # it was noise, and that's over
        if kind in self._seen:
            self._seen[kind] += 1
            self._pending[kind] = f
            other = self._pending.get('GGA' if kind == 'RMC' else 'RMC')
            if other and other[1] == f[1]:
                return self._pair()
        if self._good >= UNPAIRED:
            self.problem = self._unpaired()
        return None, None

    def _noise(self):
        self._bad += 1
        if self._bad >= BAD_LINES:
            self.problem = ('the last %d lines were not NMEA sentences -- check the baud rate (a NEO-6M starts at '
                            '9600) and that the GPS\'s TX goes to the board\'s RX pin' % BAD_LINES)
        return None, None

    def _unpaired(self):
        missing = [k for k in ('RMC', 'GGA') if not self._seen[k]]
        what = ('no %s sentence' % ' or '.join(missing)) if missing else 'no RMC and GGA with the same time'
        return ('%s in the last %d sentences -- the node needs both RMC and GGA: turn them on in the receiver'
                % (what, UNPAIRED))

    def _pair(self):
        rmc, gga = self._pending['RMC'], self._pending['GGA']
        self._pending = {}
        self._seen = {'RMC': 0, 'GGA': 0}
        self._good = 0
        self.problem = None
        try:
            fix = make_fix(rmc, gga)
        except ValueError:                   # a good checksum on a field that isn't a number: skip this epoch
            return None, None
        has_fix = fix is not None
        changed = has_fix != self._has_fix
        self._has_fix = has_fix
        return fix, (has_fix if changed else None)
