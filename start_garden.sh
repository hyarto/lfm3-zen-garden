#!/bin/sh
# Background launcher. Works from any checkout location (macOS or Linux).
set -e
cd "$(dirname "$0")"
DIR="$(pwd)"
PORT="${ZEN_PORT:-18300}"
pkill -f "uvicorn garden_server:app --host 0.0.0.0 --port $PORT" 2>/dev/null || true
sleep 0.5
nohup "$DIR/.venv/bin/uvicorn" garden_server:app \
  --host 0.0.0.0 --port "$PORT" --log-level info --timeout-graceful-shutdown 3 \
  > "$DIR/server.log" 2>&1 < /dev/null &
echo $! > "$DIR/server.pid"
echo "Started Zen Garden PID=$(cat "$DIR/server.pid") on :$PORT"
