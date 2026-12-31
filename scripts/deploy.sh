#!/usr/bin/env bash
# Runs the tests and copies the code to the live folder the routine uses.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="${TIK_LIVE_DIR:-/mnt/project-files/app-data}"
mkdir -p "$DEST/lib"
cd "$ROOT/lib" && python3 -I test_calc.py
python3 -I "$ROOT/scripts/check_rules.py"
cp "$ROOT/lib/calc.py" "$ROOT/lib/test_calc.py" "$ROOT/lib/tg.py" "$DEST/lib/"
cp "$ROOT/lib/px_tool.py" "$DEST/px_tool.py"
if [ -f "$DEST/config.json" ]; then python3 -I "$ROOT/scripts/render_routine.py" > "$DEST/morning.rendered.md" && echo "rendered routine -> $DEST/morning.rendered.md"; fi
echo "deployed $(git -C "$ROOT" rev-parse --short HEAD 2>/dev/null || echo local) to $DEST"
