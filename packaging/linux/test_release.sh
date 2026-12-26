#!/usr/bin/env bash
# Installs the .deb made by build.sh, uses and removes it, then tries the AppImage.
# It changes the Loomflow installed on this computer, so it is meant for GitHub Actions or a spare computer.
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
version=$(node -p "require('$root/frontend/package.json').version")
export SHOTS=$root/build/screenshots
mkdir -p "$SHOTS"
data=$HOME/.local/share/loomflow
smoke() { python3 "$root/packaging/smoke_test.py" "$@"; }
gone() { if [ -e "$1" ]; then echo "$1 was left behind" >&2; exit 1; fi; }

echo "== Install the .deb and use it"
sudo dpkg -i "$root/build/release/Loomflow-$version-Linux-amd64.deb"
if find /opt/loomflow/app/backend -type d \( -name uploads -o -name outputs -o -name workflows -o -name .autosaves -o -name .loomflow \) | grep .; then
  echo "Personal folders were shipped" >&2; exit 1
fi
(cd "$root/frontend" && npx playwright install chromium)
smoke /usr/bin/loomflow node "$root/packaging/screenshot.mjs"

echo "== In a window, in a session with a screen"
xvfb-run -a -s "-screen 0 800x600x24" bash -c '
  loomflow & sleep 12
  import -window root "$SHOTS/linux-window.png"
  loomflow --quit; wait'

echo "== Remove it"
echo "a" > "$data/uploads/mine.csv"
sudo dpkg -r loomflow
gone /opt/loomflow; gone /usr/bin/loomflow
[ -f "$data/uploads/mine.csv" ] || { echo "Removing it also removed the user's files" >&2; exit 1; }

echo "== AppImage, in a folder with spaces and accents"
mkdir -p "$root/build/Zoë's tools"
cp "$root/build/release/Loomflow-$version-Linux-x86_64.AppImage" "$root/build/Zoë's tools/Loomflow.AppImage"
chmod +x "$root/build/Zoë's tools/Loomflow.AppImage"
smoke "$root/build/Zoë's tools/Loomflow.AppImage"
echo "Everything works."
