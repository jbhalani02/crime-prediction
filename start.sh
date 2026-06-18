#!/usr/bin/env bash
# ============================================================================
#  AI Crime Intelligence System — macOS/Linux one-command launcher
# ============================================================================
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Starting AI Crime Intelligence System..."

# --- Backend ---
echo "→ Launching FastAPI backend on http://127.0.0.1:8000"
cd "$ROOT/backend"
[ -d venv ] && source venv/bin/activate || true
uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!

sleep 3

# --- Frontend ---
echo "→ Launching Next.js frontend on http://localhost:3000"
cd "$ROOT/frontend"
[ -d node_modules ] || npm install
npm run dev &
FRONTEND_PID=$!

echo ""
echo "Both services running."
echo "  Frontend : http://localhost:3000"
echo "  API docs : http://127.0.0.1:8000/docs"
echo "  Login    : admin / admin123"
echo ""
echo "Press Ctrl+C to stop."

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null" EXIT
wait
