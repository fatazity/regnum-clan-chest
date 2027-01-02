#!/usr/bin/env bash
# Launch Champions of Regnum with the crafting recipe capture hook loaded.
#
#   ./run_with_crafting_capture.sh                    # normal ~/regnum install
#   GAME_DIR=~/regnum2 ./run_with_crafting_capture.sh
#
# Same preload mechanism as run_with_capture.sh, pointed at
# scripts/crafting_hook.lua instead of scripts/clan_chest_hook.lua.
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GAME_DIR="${GAME_DIR:-$HOME/regnum}"
OUT_DIR="${CLAN_CHEST_OUT_DIR:-$PROJECT_DIR/data}"

export CLAN_CHEST_OUT_DIR="$OUT_DIR"
export CLAN_CHEST_HOOK_LUA="$PROJECT_DIR/scripts/crafting_hook.lua"

mkdir -p "$OUT_DIR"
# A marker from a previous session (clan chest or crafting) would make the
# preload think a hook is already installed, so always clear it before launch.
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

echo "capture output: $OUT_DIR/crafting_capture.json"
echo "native log:     $OUT_DIR/clan_chest_hook_native.log"
echo "lua log:        $OUT_DIR/crafting_hook_lua.log"
echo "launching:      $GAME_DIR/rolauncher"
echo
echo "open the Crafting window in-game; click through each recipe category"
echo "(material / weapon / enhancement / armour) and select individual"
echo "recipes so their needed-materials list gets captured."

cd "$GAME_DIR"
exec ./rolauncher "$@"
