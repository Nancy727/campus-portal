#!/usr/bin/env bash
# Blue-green deploy. Usage: deploy.sh <image:tag>
# 1. start the new image in the idle colour  2. wait until healthy
# 3. switch nginx to it  4. drain and stop the old colour
# If the health check fails, the new container is removed and the old colour keeps serving: automatic rollback.
set -euo pipefail

IMAGE="${1:?usage: deploy.sh <image:tag>}"
NETWORK="${NETWORK:-campus}"
ENV_FILE="${ENV_FILE:-/opt/campus-portal/.env}"
STATE_DIR="${STATE_DIR:-/var/jenkins_home/campus-state}"
HEALTH_RETRIES="${HEALTH_RETRIES:-30}"
DRAIN_SECONDS="${DRAIN_SECONDS:-10}"
mkdir -p "$STATE_DIR"

start=$(date +%s)
active=$(docker exec campus-nginx cat /etc/nginx/upstream/color 2>/dev/null || echo none)
if [ "$active" = "blue" ]; then new=green; else new=blue; fi
echo "[deploy] active=$active -> deploying $IMAGE as $new"

docker rm -f "app_$new" >/dev/null 2>&1 || true
docker run -d --name "app_$new" --network "$NETWORK" --restart unless-stopped \
  --env-file "$ENV_FILE" -e APP_COLOR="$new" -e APP_VERSION="$IMAGE" \
  --memory 400m "$IMAGE" >/dev/null

healthy=false
for i in $(seq 1 "$HEALTH_RETRIES"); do
  if docker exec "app_$new" python -m core.healthcheck >/dev/null 2>&1; then
    healthy=true
    break
  fi
  sleep 2
done

if [ "$healthy" != "true" ]; then
  echo "[deploy] app_$new failed its health check -> ROLLBACK (traffic stays on $active)"
  docker logs --tail 40 "app_$new" || true
  docker rm -f "app_$new" >/dev/null 2>&1 || true
  exit 1
fi

docker exec campus-nginx /switch.sh "$new"
echo "$IMAGE" > "$STATE_DIR/last_good_image"

if [ "$active" != "none" ] && [ "$active" != "$new" ]; then
  echo "[deploy] draining $active for ${DRAIN_SECONDS}s"
  sleep "$DRAIN_SECONDS"
  docker stop "app_$active" >/dev/null 2>&1 || true   # kept (stopped) for a quick manual rollback
fi

took=$(( $(date +%s) - start ))
echo "$(date -Iseconds) deploy $IMAGE colour=$new seconds=$took" >> "$STATE_DIR/deploys.log"
echo "[deploy] done: $new is live in ${took}s"
