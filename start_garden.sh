#!/bin/sh
# Background launcher. Works from any checkout location (macOS or Linux).
set -e
cd "$(dirname "$0")"
DIR="$(pwd)"
PORT="${ZEN_PORT:-18300}"
NEUTRINO_PORT="${NEUTRINO_PORT:-18301}"

# Auto-enable hybrid mode (Neutrino-2 26.4B brain + LFM3-VL eyes) when local Neutrino-2 weights exist
if [ -z "$ZEN_BACKEND" ] && [ -f "$DIR/models/fermion/neutrino-2-mac.weights" ] && [ -x "$DIR/.venv-fermion/bin/fermion" ]; then
  if ! curl -sf "http://127.0.0.1:$NEUTRINO_PORT/health" >/dev/null 2>&1; then
    "$DIR/start_neutrino.sh"
    i=0
    while ! curl -sf "http://127.0.0.1:$NEUTRINO_PORT/health" >/dev/null 2>&1; do
      i=$((i + 1))
      if [ "$i" -ge 30 ]; then break; fi
      sleep 1
    done
  fi
  if curl -sf "http://127.0.0.1:$NEUTRINO_PORT/health" >/dev/null 2>&1; then
    export ZEN_BACKEND="hybrid"
    export OPENAI_BASE_URL="${OPENAI_BASE_URL:-http://127.0.0.1:$NEUTRINO_PORT/v1}"
    export ZEN_REMOTE_MODEL="${ZEN_REMOTE_MODEL:-neutrino-2}"
  fi
fi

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
echo "Started Zen Garden PID=$(cat "$DIR/server.pid") on :$PORT (backend=${ZEN_BACKEND:-mlx})"
