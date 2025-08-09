#!/usr/bin/with-contenv bash
set -euo pipefail

CONFIG_PATH=/data/options.json

URL=$(jq -r '.url' "$CONFIG_PATH")
POLL=$(jq -r '.poll_seconds' "$CONFIG_PATH")
EVENT_TYPE=$(jq -r '.event_type' "$CONFIG_PATH")

export URL POLL EVENT_TYPE
exec /usr/local/bin/cap2ha.py
