#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
git fetch origin main
git pull --ff-only origin main
BUILD_SHA="$(git rev-parse --short HEAD)"
export BUILD_SHA

if docker compose version >/dev/null 2>&1; then
  COMPOSE_CMD="docker compose"
else
  COMPOSE_CMD="docker-compose"
fi

$COMPOSE_CMD build --build-arg BUILD_SHA="$BUILD_SHA"
$COMPOSE_CMD up -d --force-recreate --remove-orphans
docker image prune -f

echo "Waiting for Academic PPT Studio health check (BUILD_SHA=$BUILD_SHA)..."
HEALTH_OK=0
for i in $(seq 1 15); do
  if RESP=$(curl -sf http://127.0.0.1/api/health 2>/dev/null); then
    echo "Live health: $RESP"
    HEALTH_OK=1
    break
  fi
  sleep 1
done
if [ "$HEALTH_OK" -ne 1 ]; then
  echo "Warning: /api/health did not respond within 15s; check 'docker logs academic-ppt-studio'."
fi
echo "Academic PPT Studio updated to $BUILD_SHA and running on port 80 (if browser shows old UI, press Ctrl+F5)."
