# Third-party software

Every third-party dependency of a bundle, tool or test in this repository, with its licence. Update it in the same
change as the dependency (AGENTS.md, "Third-party code"). Versions and licences come from the package's own metadata or
licence file, not memory.

## Bundles (code that runs on a board)

| Bundle | Third-party code |
|---|---|
| `home-assistant` | None. Board code uses MicroPython and what the ThingStudio user guide documents. |
| `wake-on-lan` | None. Board code uses MicroPython and what the ThingStudio user guide documents. |
| `neo6m` | None. Board code uses MicroPython and what the ThingStudio user guide documents. |
| `esp32-cam` | Firmware, not shipped in the bundle: the user flashes [micropython-camera-API](https://github.com/cnadler86/micropython-camera-API) v0.6.2 (tag commit 8df3f70b20e52adad24f3f3de42628366f11cc06), AI_THINKER image, MIT (its LICENSE). The node imports its `camera` module. Image SHA-256 not yet recorded: record it at the first download. |
| `vl53l0x` | `lib/vl53l0x.py` is ported from [vl53l0x-arduino](https://github.com/pololu/vl53l0x-arduino) 1.3.1 (commit 9f3773cb48d4e4e844d689cfc529a06f96d1d264), MIT (Pololu), with parts derived from ST's VL53L0X API (STSW-IMG005), BSD 3-clause (both in its LICENSE.txt, shipped as `LICENSE-vl53l0x-arduino.txt` in the bundle). No package installed: source carried in the bundle. |
| `ld2410c` | None. The protocol is written from Hi-Link's manual. Board code uses MicroPython and what the ThingStudio user guide documents. |

## Tools

| Package | Version | Licence | Used by | Pinned in |
|---|---|---|---|---|
| paho-mqtt | 2.2.0 (wheel, PyPI) | EPL-2.0 OR BSD-3-Clause | `home-assistant/tools/ha-probe.py`, `ha-cleanup.py` | `home-assistant/tools/requirements.txt` (sha256) |

## Test toolchains (built in a work folder outside the repository, never shipped)

| Component | Version | Licence | Source | Pinned in |
|---|---|---|---|---|
| ThingStudio (`thingstudio-compile`) | v0.14.0 (`main` @ 416f886f) | Apache-2.0 | github.com/mkarliner/ThingStudio | `home-assistant/THINGSTUDIO_VERSION` (full commit) |
| MicroPython (unix port) | v1.29.0 @ 0fd6c573 | MIT | github.com/micropython/micropython | `home-assistant/test/MICROPYTHON_VERSION` (full commit) |
| CPython (for ThingStudio's build) | 3.12.16 | PSF-2.0 | uv's managed download (checksummed by uv) | `uv python install 3.12.16` in `home-assistant/test/setup.sh` |
| ThingStudio (`thingstudio-compile`) | `main` @ d8b08089 (2026-12-18, 20 commits after v0.17.3) | Apache-2.0 | github.com/mkarliner/ThingStudio | `wake-on-lan/THINGSTUDIO_VERSION` (full commit) |
| MicroPython (unix port) | v1.29.0 @ 0fd6c573 | MIT | github.com/micropython/micropython | `wake-on-lan/test/MICROPYTHON_VERSION` (full commit) |
| ThingStudio (`thingstudio-compile`) | `main` @ d8b08089 (2026-12-18, 20 commits after v0.17.3) | Apache-2.0 | github.com/mkarliner/ThingStudio | `esp32-cam/THINGSTUDIO_VERSION` (full commit) |
| ThingStudio (`thingstudio-compile`) | `main` @ d8b08089 (2026-12-18, 20 commits after v0.17.3) | Apache-2.0 | github.com/mkarliner/ThingStudio | `vl53l0x/THINGSTUDIO_VERSION` (full commit) |
| MicroPython (unix port) | v1.29.0 @ 0fd6c573 | MIT | github.com/micropython/micropython | `vl53l0x/test/MICROPYTHON_VERSION` (full commit) |
| Pololu vl53l0x-arduino (compiled into `tools/make-reference.sh`'s reference) | 1.3.1 @ 9f3773cb | MIT; ST parts BSD 3-clause | github.com/pololu/vl53l0x-arduino | `vl53l0x/test/POLOLU_VERSION` (full commit) |
| ThingStudio (`thingstudio-compile`) | v0.18.0 (`main` @ ccd913bd) | Apache-2.0 | github.com/mkarliner/ThingStudio | `neo6m/THINGSTUDIO_VERSION` (full commit) |
| MicroPython (unix port, also built with 32-bit floats) | v1.29.0 @ 0fd6c573 | MIT | github.com/micropython/micropython | `neo6m/test/MICROPYTHON_VERSION` (full commit) |
| ThingStudio (`thingstudio-compile`) | v0.18.0 @ ccd913bd | Apache-2.0 | github.com/mkarliner/ThingStudio | `ld2410c/THINGSTUDIO_VERSION` (full commit) |
| MicroPython (unix port) | v1.29.0 @ 0fd6c573 | MIT | github.com/micropython/micropython | `ld2410c/test/MICROPYTHON_VERSION` (full commit) |

ThingStudio's own build pulls its npm and Python packages from its lockfile and hashed requirements; they're
ThingStudio's dependencies and are listed in its ledger, not here. `uv` is the device shell's own, not fetched.
