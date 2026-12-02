#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
git fetch origin main
git reset --hard origin/main
BUILD_SHA="$(git rev-parse --short HEAD)"
export BUILD_SHA

if docker compose version >/dev/null 2>&1; then
  COMPOSE_CMD="docker compose"
else
  COMPOSE_CMD="docker-compose"
fi

$COMPOSE_CMD build --build-arg BUILD_SHA="$BUILD_SHA"
$COMPOSE_CMD pull caddy || true
# Recreate backend first so host port 80 is released cleanly before Caddy binds 80/443
$COMPOSE_CMD up -d --force-recreate --remove-orphans academic-ppt-studio
$COMPOSE_CMD up -d --force-recreate caddy
docker image prune -f

echo "Waiting for Academic PPT Studio health check (BUILD_SHA=$BUILD_SHA)..."
HEALTH_OK=0
for i in $(seq 1 30); do
  if RESP=$(curl -sf http://127.0.0.1/api/health 2>/dev/null); then
    echo "Live health (HTTP): $RESP"
    HEALTH_OK=1
    break
  fi
  sleep 1
done
if [ "$HEALTH_OK" -ne 1 ]; then
  echo "Warning: /api/health did not respond within 30s; check 'docker logs academic-ppt-studio' and 'docker logs academic-ppt-caddy'."
fi

echo "Checking automatic HTTPS for https://yzckhub.cn/api/health ..."
for i in $(seq 1 15); do
  if HTTPS_RESP=$(curl -sf https://yzckhub.cn/api/health 2>/dev/null); then
    echo "Live health (HTTPS): $HTTPS_RESP"
    break
  fi
  sleep 2
done
echo "Academic PPT Studio updated to $BUILD_SHA and running on https://yzckhub.cn (80/443 via Caddy)."
