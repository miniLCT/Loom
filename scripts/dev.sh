#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "🧵 Starting Loom（织讯）Backend + Frontend..."

cleanup() {
  echo ""
  echo "Stopping Loom services..."
  kill 0 2>/dev/null || true
}
trap cleanup EXIT INT TERM

(
  cd "$ROOT_DIR/backend"
  exec .venv/bin/uvicorn app.main:app --reload --port 8000
) &

(
  cd "$ROOT_DIR/frontend"
  exec npm run dev
) &

echo "✨ Loom Web UI:  http://localhost:3000"
echo "⚡ Loom API Doc: http://localhost:8000/docs"
wait
