#!/usr/bin/env bash
# Starts FLOWSTATE on 127.0.0.1 only. Run ./setup.sh first.
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -x backend/.venv/bin/uvicorn ]; then
  echo "Backend is not installed. Run ./setup.sh first."
  exit 1
fi
if [ ! -f frontend/dist/index.html ]; then
  echo "Frontend is not built. Run ./setup.sh first."
  exit 1
fi

PORT="${FLOWSTATE_PORT:-8765}"
echo "FLOWSTATE is starting at http://127.0.0.1:${PORT}"
echo "Data directory: ${FLOWSTATE_DATA_DIR:-$HOME/FLOWSTATE-Data}"
cd backend
exec .venv/bin/uvicorn app.main:create_app --factory --host 127.0.0.1 --port "${PORT}"
