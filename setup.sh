#!/usr/bin/env bash
# One-time setup: Python virtualenv, backend dependencies, frontend packages and production build.
set -euo pipefail
cd "$(dirname "$0")"

command -v python3 >/dev/null || { echo "python3 is required"; exit 1; }
command -v node >/dev/null || { echo "Node.js 20+ is required"; exit 1; }

echo "==> Backend virtualenv"
python3 -m venv backend/.venv
backend/.venv/bin/pip install --quiet --upgrade pip
backend/.venv/bin/pip install --quiet -r backend/requirements.txt

echo "==> Backend tests"
(cd backend && .venv/bin/python -m pytest -q)

echo "==> Frontend packages"
(cd frontend && npm install --no-audit --no-fund)

echo "==> Frontend production build"
(cd frontend && npm run build)

echo "Setup complete. Run ./start.sh to open FLOWSTATE on http://127.0.0.1:8765"
