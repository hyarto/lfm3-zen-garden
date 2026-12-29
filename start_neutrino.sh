#!/bin/sh
set -e
cd "$(dirname "$0")"
DIR="$(pwd)"
PORT="${NEUTRINO_PORT:-18301}"
HOST="${NEUTRINO_HOST:-127.0.0.1}"
export FERMION_MODEL_DIR="${FERMION_MODEL_DIR:-$DIR/models/fermion}"
PATTERN="fermion serve neutrino-2.*--port $PORT"
pkill -f "$PATTERN" 2>/dev/null || true
sleep 1
EXTRA_ARGS=""
if [ -n "$NEUTRINO_API_KEY" ]; then
  EXTRA_ARGS="--api-key $NEUTRINO_API_KEY"
fi
nohup "$DIR/.venv-fermion/bin/fermion" serve neutrino-2 \
  --host "$HOST" --port "$PORT" --kv auto --ctx 32k --effort none --cors $EXTRA_ARGS \
  > "$DIR/neutrino.log" 2>&1 < /dev/null &
echo $! > "$DIR/neutrino.pid"
echo "Started Neutrino-2 PID=$(cat "$DIR/neutrino.pid") on $HOST:$PORT"
