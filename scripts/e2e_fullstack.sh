#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

BACKEND_HOST="127.0.0.1"
BACKEND_PORT="8000"
FRONTEND_HOST="127.0.0.1"
FRONTEND_PORT="5173"
START_DAY="0"
END_DAY="10"
REWIND_DAY="5"
AUTO_ROLLBACK="1"
KEEP_RUNNING="0"
POLL_INTERVAL="1"

BACKEND_PID=""
FRONTEND_PID=""

usage() {
  cat <<USAGE
Usage: bash scripts/e2e_fullstack.sh [options]

Options:
  --start-day N           Start day (default: 0)
  --end-day N             End day (default: 10)
  --rewind-day N          Rewind day for timeline B (default: 5)
  --backend-port N        Backend port (default: 8000)
  --frontend-port N       Frontend port (default: 5173)
  --no-rollback           Only run Timeline A
  --keep-running          Keep backend/frontend alive after simulation
  -h, --help              Show this help
USAGE
}

log() {
  printf '[e2e] %s\n' "$*"
}

cleanup() {
  if [[ "$KEEP_RUNNING" == "1" ]]; then
    log "--keep-running enabled, skipping process cleanup"
    return
  fi

  if [[ -n "$FRONTEND_PID" ]] && kill -0 "$FRONTEND_PID" 2>/dev/null; then
    log "stopping frontend pid=$FRONTEND_PID"
    kill "$FRONTEND_PID" 2>/dev/null || true
  fi
  if [[ -n "$BACKEND_PID" ]] && kill -0 "$BACKEND_PID" 2>/dev/null; then
    log "stopping backend pid=$BACKEND_PID"
    kill "$BACKEND_PID" 2>/dev/null || true
  fi
}

trap cleanup EXIT INT TERM

while [[ $# -gt 0 ]]; do
  case "$1" in
    --start-day)
      START_DAY="$2"; shift 2 ;;
    --end-day)
      END_DAY="$2"; shift 2 ;;
    --rewind-day)
      REWIND_DAY="$2"; shift 2 ;;
    --backend-port)
      BACKEND_PORT="$2"; shift 2 ;;
    --frontend-port)
      FRONTEND_PORT="$2"; shift 2 ;;
    --no-rollback)
      AUTO_ROLLBACK="0"; shift ;;
    --keep-running)
      KEEP_RUNNING="1"; shift ;;
    -h|--help)
      usage; exit 0 ;;
    *)
      echo "Unknown argument: $1" >&2
      usage
      exit 1 ;;
  esac
done

if [[ ! -f "v1/config/simulation.yaml" ]]; then
  echo "Missing v1/config/simulation.yaml. Copy from v1/config/simulation.example.yaml first." >&2
  exit 1
fi

mkdir -p .tmp

log "starting backend on http://${BACKEND_HOST}:${BACKEND_PORT}"
python -m uvicorn backend.main:app --host "$BACKEND_HOST" --port "$BACKEND_PORT" --reload \
  > .tmp/backend.e2e.log 2>&1 &
BACKEND_PID="$!"

log "starting frontend on http://${FRONTEND_HOST}:${FRONTEND_PORT}"
(
  cd frontend
  npm run dev -- --host "$FRONTEND_HOST" --port "$FRONTEND_PORT"
) > .tmp/frontend.e2e.log 2>&1 &
FRONTEND_PID="$!"

wait_http() {
  local url="$1"
  local name="$2"
  local max_retry="60"

  for ((i=1; i<=max_retry; i++)); do
    if curl -sS "$url" >/dev/null 2>&1; then
      log "$name is ready: $url"
      return 0
    fi
    sleep 1
  done

  echo "$name not ready after ${max_retry}s: $url" >&2
  echo "backend log tail:" >&2
  tail -n 40 .tmp/backend.e2e.log >&2 || true
  echo "frontend log tail:" >&2
  tail -n 40 .tmp/frontend.e2e.log >&2 || true
  return 1
}

wait_http "http://${BACKEND_HOST}:${BACKEND_PORT}/simulation/status" "backend"
wait_http "http://${FRONTEND_HOST}:${FRONTEND_PORT}" "frontend"

log "reset simulation state"
curl -sS -X POST "http://${BACKEND_HOST}:${BACKEND_PORT}/simulation/reset" >/dev/null

log "set speed to max for e2e"
curl -sS -X POST "http://${BACKEND_HOST}:${BACKEND_PORT}/simulation/speed" \
  -H 'Content-Type: application/json' \
  -d '{"speed":"max"}' >/dev/null

log "start timeline A: day ${START_DAY} -> ${END_DAY}, rewind_day=${REWIND_DAY}"
curl -sS -X POST "http://${BACKEND_HOST}:${BACKEND_PORT}/simulation/start" \
  -H 'Content-Type: application/json' \
  -d "{\"start_day\":${START_DAY},\"end_day\":${END_DAY},\"rewind_day\":${REWIND_DAY}}" >/dev/null

poll_until() {
  local target="$1"
  local title="$2"

  while true; do
    local status_json
    status_json="$(curl -sS "http://${BACKEND_HOST}:${BACKEND_PORT}/simulation/status")"
    local status
    local timeline
    local day

    status="$(python -c 'import json,sys; print(json.load(sys.stdin).get("status",""))' <<<"$status_json")"
    timeline="$(python -c 'import json,sys; print(json.load(sys.stdin).get("timeline",""))' <<<"$status_json")"
    day="$(python -c 'import json,sys; print(json.load(sys.stdin).get("current_day",-1))' <<<"$status_json")"

    log "${title} status=${status} timeline=${timeline} day=${day}"

    if [[ "$status" == "$target" ]]; then
      return 0
    fi

    sleep "$POLL_INTERVAL"
  done
}

poll_until "done_a" "timeline A"

if [[ "$AUTO_ROLLBACK" == "1" ]]; then
  log "trigger rollback -> timeline B"
  curl -sS -X POST "http://${BACKEND_HOST}:${BACKEND_PORT}/simulation/rollback" >/dev/null
  poll_until "done" "timeline B"
fi

log "simulation finished"
log "results: v1/results/timeline_a/results.json"
if [[ "$AUTO_ROLLBACK" == "1" ]]; then
  log "results: v1/results/timeline_b/results.json"
fi

if [[ "$KEEP_RUNNING" == "1" ]]; then
  log "backend log: .tmp/backend.e2e.log"
  log "frontend log: .tmp/frontend.e2e.log"
  log "services kept running. press Ctrl+C to stop this script."
  wait
fi
