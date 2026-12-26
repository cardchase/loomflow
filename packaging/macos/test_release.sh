#!/usr/bin/env bash
# Copies the app from the .dmg made by build.sh to Applications, and uses it.
# It replaces the Loomflow on this Mac, so it is meant for GitHub Actions or a spare Mac.
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
export SHOTS=$root/build/screenshots
mkdir -p "$SHOTS"

echo "== Install from the disk image"
disk=$(mktemp -d)
hdiutil attach -quiet -nobrowse -readonly -mountpoint "$disk" "$root"/build/release/*.dmg
rm -rf /Applications/Loomflow.app
cp -R "$disk/Loomflow.app" /Applications/
hdiutil detach -quiet "$disk"
backend=/Applications/Loomflow.app/Contents/Resources/app/backend
if find "$backend" -type d \( -name uploads -o -name outputs -o -name workflows -o -name .autosaves -o -name .loomflow \) | grep .; then
  echo "Personal folders were shipped" >&2; exit 1
fi
codesign --verify --strict /Applications/Loomflow.app

echo "== Use it"
(cd "$root/frontend" && npx playwright install chromium)
python3 "$root/packaging/smoke_test.py" /Applications/Loomflow.app/Contents/MacOS/Loomflow node "$root/packaging/screenshot.mjs"
codesign --verify --strict /Applications/Loomflow.app  # Using it must not change anything inside.

echo "== Open it the way a person does"
open /Applications/Loomflow.app
sleep 1
screencapture -x "$SHOTS/mac-starting.png" || true
for _ in $(seq 60); do curl -fs http://127.0.0.1:8000/api/health && break; sleep 1; done
curl -fs http://127.0.0.1:8000/api/health
sleep 3
screencapture -x "$SHOTS/mac-running.png" || true
osascript -e 'tell application id "dev.loomflow.app" to quit' || pkill -TERM -x Loomflow
for _ in $(seq 20); do pgrep -f "python3 -s desktop.py" >/dev/null || break; sleep 1; done
if pgrep -fl "python3 -s desktop.py"; then echo "The engine is still running" >&2; exit 1; fi
echo "Everything works."
