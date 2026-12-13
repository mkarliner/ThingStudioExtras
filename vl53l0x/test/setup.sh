#!/usr/bin/env bash
# vl53l0x test setup: fetch and build what the set's tests need, in a work folder.
#
# Usage: bash vl53l0x/test/setup.sh [workdir]      (default: $HOME/work)
#
# Fetches, each at the full commit pinned in this set, and fails if a checkout is anywhere else:
#  - mkarliner/ThingStudio (../THINGSTUDIO_VERSION): builds the check command the way the user guide's "Check a flow
#    without the editor" says (Node.js 22): npm ci --ignore-scripts, then npm run build:cli, in editor/.
#  - micropython/micropython (MICROPYTHON_VERSION): its unix port, for vectors_test.py and node_test.py. Only the
#    submodules the unix port needs (make submodules), at the commits the pinned tree records.
#  - pololu/vl53l0x-arduino (POLOLU_VERSION): the library the driver is ported from. Nothing is built from it here;
#    tools/make-reference.sh compiles it to remake test/vectors/reference.json.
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

pin() { sed -n "s/^commit: \([0-9a-f]\{40\}\).*/\1/p" "$1"; }

fetch() {   # fetch <url> <dir> <pin>
    if [ ! -d "$2/.git" ]; then
        git clone "$1" "$2"
    fi
    local head
    head="$(git -C "$2" rev-parse HEAD)"
    if [ "$head" != "$3" ]; then
        echo "refusing to build: $2 is at $head, the set pins $3" >&2
        echo "check it out (git -C \"$2\" fetch origin && git -C \"$2\" checkout $3), then re-run" >&2
        exit 1
    fi
}

TS_PIN="$(pin "$SET_DIR/THINGSTUDIO_VERSION")"
MP_PIN="$(pin "$SET_DIR/test/MICROPYTHON_VERSION")"
PO_PIN="$(pin "$SET_DIR/test/POLOLU_VERSION")"
if [ -z "$TS_PIN" ] || [ -z "$MP_PIN" ] || [ -z "$PO_PIN" ]; then
    echo "missing a full commit in THINGSTUDIO_VERSION, test/MICROPYTHON_VERSION or test/POLOLU_VERSION" >&2
    exit 1
fi

mkdir -p "$WORK"
fetch https://github.com/mkarliner/ThingStudio.git "$WORK/ThingStudio" "$TS_PIN"
fetch https://github.com/micropython/micropython.git "$WORK/micropython" "$MP_PIN"
fetch https://github.com/pololu/vl53l0x-arduino.git "$WORK/vl53l0x-arduino" "$PO_PIN"

(cd "$WORK/ThingStudio/editor" && npm ci --ignore-scripts && npm run build:cli)
echo "built: $WORK/ThingStudio/editor/dist-cli/thingstudio-compile.mjs (ThingStudio at $TS_PIN)"

make -C "$WORK/micropython/ports/unix" submodules
make -C "$WORK/micropython/mpy-cross"
make -C "$WORK/micropython/ports/unix"
echo "built: $WORK/micropython/ports/unix/build-standard/micropython (MicroPython at $MP_PIN)"
echo "fetched: $WORK/vl53l0x-arduino (Pololu vl53l0x-arduino at $PO_PIN)"
