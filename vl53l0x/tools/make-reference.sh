#!/usr/bin/env bash
# Build Pololu's vl53l0x-arduino against the simulated sensor in tools/reference/ and write
# test/vectors/reference.json, the reference test/vectors_test.py checks the port against.
#
# Usage: bash vl53l0x/tools/make-reference.sh [workdir]      (default: $HOME/work)
#
# Needs the Pololu checkout that test/setup.sh fetches into the work folder, at the commit in
# test/POLOLU_VERSION, and a C++ compiler (g++ or c++). Run it again only when the simulated sensor or the pin
# changes, and commit the result.
set -euo pipefail

SET_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="${1:-$HOME/work}"
POLOLU="$WORK/vl53l0x-arduino"
PIN="$(sed -n 's/^commit: \([0-9a-f]\{40\}\).*/\1/p' "$SET_DIR/test/POLOLU_VERSION")"
HEAD="$(git -C "$POLOLU" rev-parse HEAD)"
if [ "$HEAD" != "$PIN" ]; then
    echo "refusing: $POLOLU is at $HEAD, the set pins $PIN (run test/setup.sh)" >&2
    exit 1
fi
CXX="${CXX:-$(command -v g++ || command -v c++)}"
OUT="$WORK/vl53l0x-reference"
"$CXX" -std=c++17 -O1 -w -I "$SET_DIR/tools/reference" -I "$POLOLU" \
    -o "$OUT" "$SET_DIR/tools/reference/reference.cpp"
mkdir -p "$SET_DIR/test/vectors"
"$OUT" > "$SET_DIR/test/vectors/reference.json"
python3 -c "import json,sys; json.load(open(sys.argv[1]))" "$SET_DIR/test/vectors/reference.json"
echo "wrote $SET_DIR/test/vectors/reference.json"
