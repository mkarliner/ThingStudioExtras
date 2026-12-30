# gps fix: one position per GPS epoch from the NMEA lines a uart in node sends.
#
# Each line is one path: read it (lib/nmea_fix.py), report a change in the receiver's health, send what it completed.
# Bad lines aren't raised: a node error stops the chain until the next deploy, and the receiver may be fine on the next
# line. They turn the status dot to error and print one line. Only a payload that isn't text is raised, because that is
# a wiring mistake.

from nmea_fix import FixReader

_id = properties['nodeId']
_reader = FixReader()
_state = {'said': None}


def _report():
    problem = _reader.problem
    status = 'error' if problem else ('connected' if _reader.heard else None)
    if status and _state['said'] != (status, problem):
        _state['said'] = (status, problem)
        runtime.report_status(_id, status)
        if problem:
            print('gps fix: ' + problem)


async def run(msg, properties):
    line = msg['payload']
    if not isinstance(line, str):
        raise ValueError('gps fix: the payload must be one line of text, got %s -- set "send" on the uart in node '
                         'to one message per line' % type(line).__name__)
    fix, has_fix = _reader.feed(line)
    _report()
    if fix is None and has_fix is None:
        return None
    topic = msg.get('topic', '')
    out = [None, None]
    if fix is not None:
        fix['topic'] = topic
        out[0] = fix
    if has_fix is not None:
        out[1] = {'payload': has_fix, 'topic': topic}
    return out
