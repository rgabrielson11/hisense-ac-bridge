#!/bin/bash
# bump_version.sh - bump version and repackage
# Usage: bash bump_version.sh [major|minor|patch]
# Default: patch

set -e

BUMP=${1:-patch}
COMPOSE="docker-compose.yml"

# Read current version from docker-compose.yml
CURRENT=$(grep 'VERSION:' "$COMPOSE" | head -1 | grep -o '[0-9]*\.[0-9]*\.[0-9]*')
if [ -z "$CURRENT" ]; then
    echo "ERROR: Could not read current version from $COMPOSE"
    exit 1
fi

MAJOR=$(echo "$CURRENT" | cut -d. -f1)
MINOR=$(echo "$CURRENT" | cut -d. -f2)
PATCH=$(echo "$CURRENT" | cut -d. -f3)

case "$BUMP" in
    major) MAJOR=$((MAJOR + 1)); MINOR=0; PATCH=0 ;;
    minor) MINOR=$((MINOR + 1)); PATCH=0 ;;
    patch) PATCH=$((PATCH + 1)) ;;
    *)     echo "Usage: $0 [major|minor|patch]"; exit 1 ;;
esac

NEW="${MAJOR}.${MINOR}.${PATCH}"

echo "Bumping version: ${CURRENT} -> ${NEW} (${BUMP})"

# Update docker-compose.yml
sed -i "s/VERSION: \"${CURRENT}\"/VERSION: \"${NEW}\"/" "$COMPOSE"
sed -i "s/hisense-ac-patched:${CURRENT}/hisense-ac-patched:${NEW}/" "$COMPOSE"

# Update patch.py
sed -i "s/^VERSION = \"${CURRENT}\"/VERSION = \"${NEW}\"/" patch.py

echo "Updated $COMPOSE and patch.py to v${NEW}"

# Repackage zip
ZIPFILE="hisense-ac-patched-v${NEW}.zip"
cd ..
zip -r "$ZIPFILE" hisense-ac-docker/
echo "Created $ZIPFILE"
