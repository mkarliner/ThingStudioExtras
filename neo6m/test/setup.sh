#!/usr/bin/env bash
# neo6m test setup: build the pinned ThingStudio and MicroPython builds in a work folder.
#
# Usage: bash neo6m/test/setup.sh [workdir]      (default: $HOME/work)
#
# Fetches, each at the full commit pinned in this set, and fails if a checkout is anywhere else:
#  - mkarliner/ThingStudio (../THINGSTUDIO_VERSION): builds the check command the way the user guide's "Check a flow
#    without the editor" says (Node.js 22): npm ci --ignore-scripts, then npm run build:cli, in editor/.
#  - micropython/micropython (MICROPYTHON_VERSION): its unix port twice, for vectors_test.py and node_test.py: the
#    standard build (double-precision floats) and build-single, with the 32-bit floats an ESP32 or RP2040 has.
# It refuses to work in the shared ~/.thingstudio folder or inside this repository, per AGENTS.md.
set -euo pipefail

SET_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO_ROOT="$(cd "$SET_DIR/.." && pwd)"
WORK="${1:-$HOME/work}"

case "$WORK" in
    "$HOME/.thingstudio"*)
        echo "refusing work folder '$WORK': never the shared ~/.thingstudio folder" >&2
        exit 1
        ;;
    "$REPO_ROOT"*)
        echo "refusing work folder '$WORK': never inside this repository" >&2
        exit 1
        ;;
esac

pin() { sed -n "s/^$1: \([0-9a-f]\{40\}\).*/\1/p" "$2"; }

TS_PIN="$(pin commit "$SET_DIR/THINGSTUDIO_VERSION")"
MP_PIN="$(pin commit "$SET_DIR/test/MICROPYTHON_VERSION")"
if [ -z "$TS_PIN" ] || [ -z "$MP_PIN" ]; then
    echo "missing full commit in $SET_DIR/THINGSTUDIO_VERSION or $SET_DIR/test/MICROPYTHON_VERSION" >&2
    exit 1
fi

TS_REPO="$WORK/ThingStudio"
if [ ! -d "$TS_REPO/.git" ]; then
    git clone https://github.com/mkarliner/ThingStudio.git "$TS_REPO"
fi
HEAD="$(git -C "$TS_REPO" rev-parse HEAD)"
if [ "$HEAD" != "$TS_PIN" ]; then
    echo "refusing to build: $TS_REPO is at $HEAD, the set pins $TS_PIN" >&2
    echo "check it out (git -C \"$TS_REPO\" fetch origin && git -C \"$TS_REPO\" checkout $TS_PIN), then re-run" >&2
    exit 1
fi

MP_REPO="$WORK/micropython"
if [ ! -d "$MP_REPO/.git" ]; then
    git clone https://github.com/micropython/micropython.git "$MP_REPO"
fi
HEAD="$(git -C "$MP_REPO" rev-parse HEAD)"
if [ "$HEAD" != "$MP_PIN" ]; then
    echo "refusing to build: $MP_REPO is at $HEAD, the set pins $MP_PIN" >&2
    echo "check it out (git -C \"$MP_REPO\" fetch origin && git -C \"$MP_REPO\" checkout $MP_PIN), then re-run" >&2
    exit 1
fi
(cd "$TS_REPO/editor" && npm ci --ignore-scripts && npm run build:cli)
echo "built: $TS_REPO/editor/dist-cli/thingstudio-compile.mjs (ThingStudio at $TS_PIN)"

make -C "$MP_REPO/ports/unix" submodules
make -C "$MP_REPO/mpy-cross"
make -C "$MP_REPO/ports/unix"
make -C "$MP_REPO/ports/unix" BUILD=build-single CFLAGS_EXTRA=-DMICROPY_FLOAT_IMPL=1
echo "built: $MP_REPO/ports/unix/build-standard/micropython and build-single/micropython (MicroPython at $MP_PIN)"
