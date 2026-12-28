#!/usr/bin/env bash
# Rebuild the LD_PRELOAD library.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
mkdir -p native
g++ -shared -fPIC -O2 -Wall -Wextra \
    -o native/libclanchest.so native/clan_chest_hook.cpp -ldl
echo "built native/libclanchest.so"
