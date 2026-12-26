#!/usr/bin/env bash
# Sets up Loomflow the first time, then starts it and opens it in your browser.
#   ./run.sh          run Loomflow
#   ./run.sh --dev    run with live reloading, for working on the code
#   PORT=9000 ./run.sh to choose the port
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

fail() { printf '\n%s\n' "$1" >&2; exit 1; }

PYTHON=""
for name in python3 python3.13 python3.12 python3.11 python; do
  if command -v "$name" >/dev/null && "$name" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then PYTHON="$name"; break; fi
done
[ -n "$PYTHON" ] || fail "Loomflow needs Python 3.11 or newer. Get it from https://www.python.org/downloads/"
command -v npm >/dev/null || fail "Loomflow needs Node.js 22 or newer. Get it from https://nodejs.org/"

VENV=backend/venv
stamp() { cat "$@" | cksum; }

if [ ! -x "$VENV/bin/python" ]; then
  echo "Creating a Python environment..."
  "$PYTHON" -m venv "$VENV" || fail "Could not create a Python environment. On Debian or Ubuntu, install the python3-venv package."
fi
want=$(stamp backend/requirements.txt)
if [ "$(cat "$VENV/.installed" 2>/dev/null)" != "$want" ]; then
  echo "Installing the engine..."
  "$VENV/bin/python" -m pip install --quiet --disable-pip-version-check -r backend/requirements.txt
  echo "$want" > "$VENV/.installed"
fi
want=$(stamp frontend/package-lock.json)
if [ "$(cat frontend/node_modules/.installed 2>/dev/null)" != "$want" ]; then
  echo "Installing the interface..."
  (cd frontend && npm ci --no-fund --no-audit --loglevel=error)
  echo "$want" > frontend/node_modules/.installed
fi

port_free() { "$PYTHON" -c 'import socket, sys; s = socket.socket(); s.settimeout(.3); sys.exit(s.connect_ex(("127.0.0.1", int(sys.argv[1]))) == 0)' "$1"; }
PORT="${PORT:-8000}"
while ! port_free "$PORT"; do echo "Port $PORT is in use, trying $((PORT + 1))."; PORT=$((PORT + 1)); done
export PORT

pids=()
stop() { trap - EXIT; [ "${#pids[@]}" -eq 0 ] || kill "${pids[@]}" 2>/dev/null || true; }
trap stop EXIT
trap 'exit 0' INT TERM

if [ "${1:-}" = "--dev" ]; then
  address="http://localhost:5173"
  (cd backend && LOOMFLOW_RELOAD=1 exec venv/bin/python run.py) & pids+=($!)
  (cd frontend && VITE_API_BASE_URL="http://127.0.0.1:$PORT" exec node node_modules/vite/bin/vite.js --strictPort) & pids+=($!)
else
  address="http://localhost:$PORT"
  if [ ! -f frontend/dist/index.html ] || [ -n "$(find frontend/src frontend/public frontend/index.html frontend/package-lock.json frontend/vite.config.js -newer frontend/dist/index.html -print -quit)" ]; then
    echo "Building the interface..."
    (cd frontend && npm run build --silent -- --logLevel error)
  fi
  (cd backend && exec venv/bin/python run.py) & pids+=($!)
fi

for _ in $(seq 60); do
  port_free "$PORT" || break
  kill -0 "${pids[0]}" 2>/dev/null || fail "Loomflow could not start. The message above says why."
  sleep 0.5
done
printf '\nLoomflow is running at %s\nPress Ctrl+C to stop it.\n\n' "$address"
if [ -z "${NO_BROWSER:-}" ]; then
  if command -v open >/dev/null; then open "$address"; elif command -v xdg-open >/dev/null && [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then xdg-open "$address" >/dev/null 2>&1 || true; fi
fi
wait
