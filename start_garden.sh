#!/bin/zsh
set -e
cd /Users/reolink/zen-garden
pkill -f "uvicorn garden_server:app" 2>/dev/null || true
sleep 0.5
nohup /Users/reolink/zen-garden/.venv/bin/uvicorn garden_server:app \
  --host 0.0.0.0 --port 18300 --log-level info \
  > /Users/reolink/zen-garden/server.log 2>&1 < /dev/null &
echo $! > /Users/reolink/zen-garden/server.pid
echo "Started Zen Garden PID=$(cat /Users/reolink/zen-garden/server.pid)"
