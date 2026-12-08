#!/bin/sh
# Usage (inside the nginx container): /switch.sh blue|green
set -e
c="$1"
if [ "$c" != "blue" ] && [ "$c" != "green" ]; then
  echo "usage: /switch.sh blue|green" >&2
  exit 2
fi
cp "/etc/nginx/upstream/$c.conf" /etc/nginx/upstream/active.conf
nginx -t -q
nginx -s reload
echo "$c" > /etc/nginx/upstream/color
echo "traffic -> $c"
