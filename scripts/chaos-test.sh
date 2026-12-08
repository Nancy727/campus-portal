#!/usr/bin/env bash
# Run ON the EC2 host (ssh in first). Kills the live app container and times recovery (your MTTR number).
#   bash scripts/chaos-test.sh            # kill and let Grafana + Jenkins self-heal
#   bash scripts/chaos-test.sh --manual   # kill only, then fix it by hand to time manual recovery
set -euo pipefail
color=$(docker exec campus-nginx cat /etc/nginx/upstream/color)
echo "Live colour: $color. Killing app_$color at $(date +%T)"
start=$(date +%s)
docker kill "app_$color" >/dev/null
docker rm "app_$color" >/dev/null   # removed so the Docker restart policy can't hide the failure
if [ "${1:-}" = "--manual" ]; then
  echo "Now recover manually. Timer runs until the portal answers again."
fi
until curl -fs -o /dev/null -H 'X-Loadtest: campus-k6' http://localhost/_stcore/health; do
  printf '.'; sleep 2
done
echo
echo "Recovered at $(date +%T): MTTR = $(( $(date +%s) - start )) seconds"
