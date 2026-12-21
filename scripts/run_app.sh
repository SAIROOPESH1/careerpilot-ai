#!/bin/sh
# Single-container entrypoint: API on loopback, Streamlit on the platform port.
set -eu
: "${APP_ENV:=demo}"
: "${PORT:=7860}"
: "${BACKEND_API_URL:=http://127.0.0.1:8000}"
export APP_ENV PORT BACKEND_API_URL
python -m alembic upgrade head
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log &
api=$!
attempt=0
until python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/health')" 2>/dev/null; do
  attempt=$((attempt + 1))
  if [ "$attempt" -ge 90 ]; then
    echo "API did not report ready" >&2
    kill "$api" 2>/dev/null || true
    exit 1
  fi
  sleep 2
done
python -m streamlit run frontend/app.py --server.address=0.0.0.0 \
  --server.headless=true --server.port="$PORT" &
ui=$!
stop() {
  kill -TERM "$ui" "$api" 2>/dev/null || true
  exit 0
}
trap stop TERM INT
set +e
wait "$ui"
code=$?
kill -TERM "$api" 2>/dev/null || true
exit "$code"
