#!/usr/bin/env bash
# Serve the filter UI and the capture data on 127.0.0.1.
set -euo pipefail
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${1:-8765}"
echo "Open http://127.0.0.1:${PORT}/web/"
cd "$PROJECT_DIR"
exec python3 -m http.server "$PORT" --bind 127.0.0.1
