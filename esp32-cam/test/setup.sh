#!/usr/bin/env bash
# esp32-cam test setup: build the pinned ThingStudio's thingstudio-compile in a work folder.
#
# Usage: bash esp32-cam/test/setup.sh [workdir]      (default: $HOME/work)
#
# It fetches mkarliner/ThingStudio at the full commit in ../THINGSTUDIO_VERSION and builds the check command the way
# the user guide's "Check a flow without the editor" says (Node.js 22): npm ci --ignore-scripts, then
# npm run build:cli, in editor/. A checkout at any other commit is a failure, not a silent rebuild. It refuses to
# build in the shared ~/.thingstudio folder or inside this repository, per AGENTS.md.
#
# Then: THINGSTUDIO_COMPILE=<workdir>/ThingStudio/editor/dist-cli/thingstudio-compile.mjs python3 esp32-cam/test/compile_test.py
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

TS_PIN="$(sed -n 's/^commit: \([0-9a-f]\{40\}\).*/\1/p' "$SET_DIR/THINGSTUDIO_VERSION")"
if [ -z "$TS_PIN" ]; then
    echo "missing full commit in $SET_DIR/THINGSTUDIO_VERSION" >&2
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

cd "$TS_REPO/editor"
npm ci --ignore-scripts
npm run build:cli
echo "built: $TS_REPO/editor/dist-cli/thingstudio-compile.mjs (ThingStudio at $TS_PIN)"
