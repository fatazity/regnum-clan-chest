#!/usr/bin/env bash
# Launch Champions of Regnum with the clan-chest capture hook loaded.
#
#   ./run_with_capture.sh                    # normal ~/regnum install
#   GAME_DIR=~/regnum2 ./run_with_capture.sh
#
# The game's own launch.sh sets LD_PRELOAD itself, so this wrapper does not call
# launch.sh.  It does the same important part (run rolauncher from the game
# directory with the preload chain) and additionally loads libclanchest.so.
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GAME_DIR="${GAME_DIR:-$HOME/regnum}"
OUT_DIR="${CLAN_CHEST_OUT_DIR:-$PROJECT_DIR/data}"

export CLAN_CHEST_OUT_DIR="$OUT_DIR"
export CLAN_CHEST_HOOK_LUA="$PROJECT_DIR/scripts/clan_chest_hook.lua"

mkdir -p "$OUT_DIR"
# A marker from a previous session would make the preload think the hook is
# already installed, so always clear it before launching.
rm -f "$OUT_DIR/clan_chest_hook_installed.txt"

# Preserve the user's existing preload (notably regnum-hideproc.so).
PRELOAD="$PROJECT_DIR/native/libclanchest.so"
if [ -f "$HOME/.local/lib/regnum-hideproc.so" ]; then
    PRELOAD="$PRELOAD:$HOME/.local/lib/regnum-hideproc.so"
fi
if [ -n "${LD_PRELOAD:-}" ]; then
    PRELOAD="$PRELOAD:$LD_PRELOAD"
fi
export LD_PRELOAD="$PRELOAD"

echo "capture output: $OUT_DIR/clan_chest_capture.json"
echo "native log:     $OUT_DIR/clan_chest_hook_native.log"
echo "lua log:        $OUT_DIR/clan_chest_hook_lua.log"
echo "launching:      $GAME_DIR/rolauncher"

cd "$GAME_DIR"
exec ./rolauncher "$@"
