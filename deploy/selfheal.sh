#!/usr/bin/env bash
# Self-healing, run by the Jenkins "campus-selfheal" job when Grafana fires an alert.
# Step 1: restart the live container. Step 2: if that fails, redeploy the last good image.
# Every recovery is logged with its duration (for your MTTR numbers).
set -uo pipefail

STATE_DIR="${STATE_DIR:-/var/jenkins_home/campus-state}"
mkdir -p "$STATE_DIR"
start=$(date +%s)
log() { echo "[selfheal] $*"; }
healthy() { docker exec "app_$1" python -m core.healthcheck >/dev/null 2>&1; }
record() { echo "$(date -Iseconds) $1 seconds=$(( $(date +%s) - start ))" >> "$STATE_DIR/mttr.log"; }

color=$(docker exec campus-nginx cat /etc/nginx/upstream/color 2>/dev/null || echo none)
log "live colour: $color"

if [ "$color" != "none" ] && docker inspect "app_$color" >/dev/null 2>&1; then
  if healthy "$color"; then
    log "app_$color is healthy, nothing to do"
    exit 0
  fi
  log "app_$color unhealthy -> restarting"
  docker restart "app_$color" >/dev/null 2>&1 || true
  for i in $(seq 1 20); do
    if healthy "$color"; then
      record "restart"
      log "recovered by restart in $(( $(date +%s) - start ))s"
      exit 0
    fi
    sleep 3
  done
fi

image=$(cat "$STATE_DIR/last_good_image" 2>/dev/null || true)
if [ -z "$image" ]; then
  log "no last good image recorded; run the main pipeline once first"
  exit 1
fi
log "restart did not help -> redeploying last good image $image"
if bash "$(dirname "$0")/deploy.sh" "$image"; then
  record "redeploy"
  log "recovered by redeploy in $(( $(date +%s) - start ))s"
else
  log "redeploy failed, needs a human"
  exit 1
fi
