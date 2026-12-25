#!/bin/sh
# Background launcher. Works from any checkout location (macOS or Linux).
set -e
cd "$(dirname "$0")"
DIR="$(pwd)"
PORT="${ZEN_PORT:-18300}"
PATTERN="uvicorn garden_server:app --host 0.0.0.0 --port $PORT"
pkill -f "$PATTERN" 2>/dev/null || true
# wait for the old server to release the port (graceful shutdown can take a few seconds)
i=0
while pgrep -f "$PATTERN" >/dev/null 2>&1; do
  i=$((i + 1))
  if [ "$i" -ge 20 ]; then pkill -9 -f "$PATTERN" 2>/dev/null || true; fi
  sleep 0.5
done
nohup "$DIR/.venv/bin/uvicorn" garden_server:app \
  --host 0.0.0.0 --port "$PORT" --log-level info --timeout-graceful-shutdown 3 \
  > "$DIR/server.log" 2>&1 < /dev/null &
echo $! > "$DIR/server.pid"
echo "Started Zen Garden PID=$(cat "$DIR/server.pid") on :$PORT"
