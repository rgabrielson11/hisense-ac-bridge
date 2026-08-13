#!/bin/bash
set -e

VERSION=$(cat /app/VERSION 2>/dev/null || echo "unknown")
echo "=========================================="
echo " hisense-ac-bridge v${VERSION}"
echo " $(date -u '+%Y-%m-%d %H:%M:%S UTC')"
echo "=========================================="

mkdir -p "$CONFIG_DIR"

# The AC unit's config_*.json (LAN key) must be provided by mounting it
# into $CONFIG_DIR at runtime - it is device-specific and not part of
# this image. run.sh will run discovery automatically if none is found.

# Start log API on port 8889
python3 /app/log_api.py &

exec /run.sh
