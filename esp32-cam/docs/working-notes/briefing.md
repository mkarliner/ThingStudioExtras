# ESP32-CAM camera node — briefing (2026-12-06)

**For the next session.** Read the repo's `AGENTS.md` first, then this.

Origin: Mike, 2026-12-06: "the main repo now has a board definition for the AI Thinker ESP32 CAM board. Make a node
that will take a snapshot from the camera. Make a test flow that will take an http request and return a snapshot."

## Where things stand

| Task | Status |
|---|---|
| Node (`esp32-cam/esp32-cam/camera_snapshot.*`) | Written. |
| Test flow (`examples/snapshot-http.flow.json`) | Written: `http in` GET `/snapshot` on port 80 → `camera snapshot` → `http response`. |
| Compile checks | `test/compile_test.py`: 18 cases, all pass against `main` @ 69ab5bd3. |
| Docs | Bundle README, `how-it-works.md`, set README; `check-docs.py` passes. |
| Board pass | Done 2026-12-06 (Mike): the example flow returns a snapshot per GET at frame sizes up to UXGA, including UXGA at quality 85; the flash LED works; repeated redeploys work. The ThingStudio runtime installs and runs on the camera image. |
| Core requests | `2026-12-06-camera-firmware.md`, `2026-12-06-board-hardware-for-hooks.md`: written, not filed. |

## Decisions

- **Firmware (Mike, 2026-12-06):** micropython-camera-API by cnadler86, chosen over lemariva's older driver and over
  waiting for a core image. Stock MicroPython (the board's `esp32-spiram` variant) and the ThingStudio images have
  no camera module. This is an exception to "board code uses MicroPython and what the user guide documents"; the
  core request asks for a supported image.
- Pins live in the compile hook, keyed by `ctx["target"]["boardId"]`, from `--board-info`. The hook refuses other
  boards and a second snapshot node, and claims the camera pins (and GPIO 4 with flash).
- The camera starts on the first message, not in setup, so a start failure is a node error and the web server stays up.

## Open

- **The image isn't pinned by hash.** The release assets page returned 403 through the session's proxy, so the
  AI_THINKER asset's exact name and SHA-256 weren't recorded. Record them in `THIRD-PARTY.md` at the first download.
  The upstream CI builds against MicroPython's latest release at build time, so the image isn't reproducible from
  the tag.
- Board pass, optional: a short capture timeout (say 100 ms) at UXGA, to see the timeout message on a board.
- Not to do: pulling the camera's ribbon cable to see the start-failure message. Mike, 2026-12-06: the cables on
  these boards are too fragile.
- The board needs frequent power cycles and runs near the limit of USB power (Mike, 2026-12-06: known for these
  boards). Expect that in the board pass; it's in the bundle README's Limits.

## Toolchain used this session

- ThingStudio `main` @ 69ab5bd3c57f4a693a044a2db54484b8ffc4856e, cloned from github.com/mkarliner/ThingStudio into
  the session workspace (depth 1); `editor/`: `npm ci --ignore-scripts`, `npm run build:cli`; Node v22.23.5.
- micropython-camera-API v0.6.2 (8df3f70b20e52adad24f3f3de42628366f11cc06) cloned, read only (README, `src/`,
  `typings/`, CI workflow) for the API. Nothing from it was built or run.
- `gh api` on the driver repo: refused (repository not enabled for the session). Release assets page: HTTP 403.
- User docs read: docs.thingstudio.net/llms-full.txt, and `docs/user-guide/` at the pinned commit for the board rows.
