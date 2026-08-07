#!/bin/bash
set -e

VERSION=$(cat /app/VERSION 2>/dev/null || echo "unknown")
echo "=========================================="
echo " hisense-ac-bridge v${VERSION}"
echo " $(date -u '+%Y-%m-%d %H:%M:%S UTC')"
echo "=========================================="

mkdir -p "$CONFIG_DIR"

echo "Copying AC config to $CONFIG_DIR..."
cp /app/seed/config_*.json "$CONFIG_DIR/"

# Start log API on port 8889
python3 /app/log_api.py &

exec /run.sh
