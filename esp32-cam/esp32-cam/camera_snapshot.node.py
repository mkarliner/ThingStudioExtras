import time
import machine

# Each snapshot is one path through named steps, and each step has one failure that names it:
#   import    the firmware's camera module          (setup, once)
#   start     the camera driver and sensor          (the first message, and each one after a failed start)
#   grab      a new frame, within timeoutMs         (every message)
#   send      the frame copied into msg['payload']
# The camera module is the micropython-camera-API driver (see the bundle README). Pins come from the compile hook.

_cam_pins = properties['cam']
_state = {'cam': None}
_lock = runtime.asyncio.Lock()   # one snapshot at a time: two requests at once would take each other's frame

try:
    import camera as _camera
except ImportError:
    _camera = None

_flash = None
if properties['flash']:
    _flash_pin = _cam_pins['flashLed']
    _flash = runtime.shared('pin', _flash_pin, ('out', 'none'),
                            lambda: machine.Pin(_flash_pin, machine.Pin.OUT))
    _flash.value(0)


def _stop():
    cam = _state['cam']
    _state['cam'] = None
    if _flash is not None:
        _flash.value(0)
    if cam is not None:
        cam.deinit()


runtime.register_cleanup('esp32cam_snapshot', _stop)


def _start():
    if _camera is None:
        raise OSError("camera snapshot: this firmware has no camera module -- flash the micropython-camera-API image "
                      "for the board (see the bundle README), then install the runtime again")
    p = _cam_pins
    try:
        cam = _camera.Camera(
            data_pins=p['data'], pclk_pin=p['pclk'], vsync_pin=p['vsync'], href_pin=p['href'],
            sda_pin=p['sda'], scl_pin=p['scl'], xclk_pin=p['xclk'], xclk_freq=p['xclkFreq'],
            powerdown_pin=p['powerdown'], reset_pin=p['reset'],
            pixel_format=_camera.PixelFormat.JPEG,
            frame_size=getattr(_camera.FrameSize, properties['frameSize']),
            jpeg_quality=properties['quality'],
            fb_count=1,
            grab_mode=_camera.GrabMode.WHEN_EMPTY)
    except Exception as e:
        raise OSError("camera snapshot: the camera didn't start (%s) -- check the camera's ribbon cable is seated, "
                      "that the firmware is the PSRAM camera image, and that the board has 5 V; "
                      "if it worked before, reset the board" % (e,))
    cam.vflip = properties['vflip']
    cam.hmirror = properties['hmirror']
    _state['cam'] = cam
    return cam


async def _grab(cam, deadline):
    # Hand back whatever frame the driver holds, then wait for the next one: with one buffer in WHEN_EMPTY mode,
    # the frame already there was taken at the last snapshot, not now.
    cam.free_buffer()
    while not cam.frame_available():
        if time.ticks_diff(deadline, time.ticks_ms()) <= 0:
            raise OSError("camera snapshot: no picture from the camera within %d ms -- try a smaller frame size or "
                          "a longer capture timeout; if it keeps failing, reset the board" % properties['timeoutMs'])
        await runtime.asyncio.sleep_ms(10)
    frame = cam.capture()
    if frame is None:
        raise OSError("camera snapshot: the camera said a picture was ready but gave none -- "
                      "try a lower JPEG quality or a smaller frame size")
    return frame


async def run(msg, properties):
    async with _lock:
        cam = _state['cam'] or _start()
        deadline = time.ticks_add(time.ticks_ms(), properties['timeoutMs'])
        try:
            if _flash is not None:
                _flash.value(1)
                await _grab(cam, deadline)    # this frame began before the LED came on: throw it away
            frame = await _grab(cam, deadline)
            msg['payload'] = bytes(frame)
            cam.free_buffer()
        finally:
            if _flash is not None:
                _flash.value(0)
        msg['width'] = cam.pixel_width
        msg['height'] = cam.pixel_height
    return msg
