# ld2410c: presence, distances and gate energies from an HLK-LD2410C radar on one of the board's UARTs.
#
# wait() is one path through named steps (the protocol is lib/ld2410c.py):
#   start    read the sensor's firmware and settings, change them if asked, turn on engineering reports
#   report   take each report, about ten a second, until one is due to be sent
# A failure sets the status dot, prints one line when the news changes, and goes back to 'start', so a sensor that's
# plugged in or fixed later is picked up without a redeploy. Nothing here raises: that would stop the flow's chain.

import asyncio
import time
import ld2410c
import machine

RETRY_MS = 5000

# The UART, from the flow's UART config. runtime.shared builds it once; settings that differ from another node's stop
# the flow, naming both (Writing custom nodes, "Pins and buses"). A property the flow file leaves out is missing here,
# so each has the config's own default. See the set's docs/how-it-works.md, "Design decisions".
_cfg = properties['uartConfigId']
_num = int(_cfg.get('bus', 1))
_tx, _rx = _cfg['tx'], _cfg['rx']
_baud = int(_cfg.get('baudrate') or 9600)
_rxbuf = int(_cfg.get('rxbuf') or 512)


def _make():
    uart = machine.UART(_num, baudrate=_baud, bits=8, parity=None, stop=1, tx=machine.Pin(_tx), rx=machine.Pin(_rx),
                        rxbuf=_rxbuf)
    runtime.register_cleanup('uart-%d' % _num, uart.deinit)
    return uart


_uart = runtime.shared('uart', _num, (_tx, _rx, None, None, _baud, 8, 'none', 1, _rxbuf), _make)
_id = properties['nodeId']
_send = properties['send']
_every = int(properties['everyMs'])
_want = properties.get('want')  # from the compile hook: the settings to give the sensor; absent to leave them
_radar = None
_msg = None
_last = None                    # what the last message was sent for: a presence, a state or a time
_said = None


def _report(status, line):
    nonlocal _said
    if _said != (status, line):
        _said = (status, line)
        runtime.report_status(_id, status)
        if line:
            print(line)


def _failure(e):
    on = 'the sensor on UART %d' % _num
    if e.step == 'open':
        return 'disconnected', ("ld2410c: no reply from %s -- check its 5 V supply, that its TX goes to GPIO %s and its "
                                "RX to GPIO %s, and the UART's baud rate (now %d; the sensor's is 256000 unless it was "
                                "changed)" % (on, _rx, _tx, _baud))
    if e.step == 'deaf':
        return 'error', ("ld2410c: %s sends reports but doesn't answer commands -- check the wire from GPIO %s to its "
                         "RX" % (on, _tx))
    if e.step == 'kept':
        return 'error', ("ld2410c: %s didn't keep its new settings (%s) -- power-cycle it; if it keeps failing, set "
                         "'sensor settings' to leave them as they are" % (on, e.detail))
    if e.step == 'restarted':
        return 'error', ("ld2410c: %s went back to basic reports, so it has restarted -- setting it up again; if this "
                         "repeats, check that its 5 V supply can give 200 mA" % on)
    if e.step == 'report':
        return 'disconnected', "ld2410c: no reports from %s for 2 s -- check its 5 V supply and its wiring" % on
    return 'error', ("ld2410c: %s stopped partway through its set-up (%s) -- trying again every 5 s; if it keeps "
                     "failing, power-cycle it" % (on, e))


def _due(r):
    # True when this report is to be sent, noting why.
    nonlocal _last
    if _send == 'all':
        return True
    if _send == 'interval':
        now = time.ticks_ms()
        if _last is not None and time.ticks_diff(now, _last) < _every:
            return False
    else:
        now = r['state'] if _send == 'state' else r['state'] != 0
        if now == _last:
            return False
    _last = now
    return True


def _message(r):
    state = r['state']
    moving, still = bool(state & 1), bool(state & 2)
    return {
        'payload': state != 0,
        'topic': '',
        'state': ld2410c.STATES[state],
        'distance': r['distance'] if state else None,
        'movingDistance': r['movingDistance'] if moving else None,
        'movingEnergy': r['movingEnergy'],
        'stillDistance': r['stillDistance'] if still else None,
        'stillEnergy': r['stillEnergy'],
        'movingGates': r['gates'][0],
        'stillGates': r['gates'][1],
        'light': r['light'],
        'out': r['out'],
        'sensor': dict(_radar.settings),
    }


async def wait(properties):
    nonlocal _radar, _msg, _last
    while True:
        try:
            if _radar is None:
                radar = ld2410c.LD2410C(_uart)
                await radar.start(_want)
                _radar = radar
                _last = None
            r = await _radar.report()
        except ld2410c.SensorError as e:
            _report(*_failure(e))
            if _radar is None:
                await asyncio.sleep_ms(RETRY_MS)
            _radar = None
            continue
        _report('connected', None)
        # States above 3 are the sensor measuring its own background noise, not a reading.
        if r['state'] <= 3 and _due(r):
            _msg = _message(r)
            return


async def emit(properties):
    return _msg
