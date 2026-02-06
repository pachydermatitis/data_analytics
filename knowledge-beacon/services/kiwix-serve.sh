#!/bin/bash
#
# Knowledge Beacon - Kiwix Server Wrapper
# Serves ZIM files (Wikipedia, etc.) via Kiwix
#

set -e

ZIM_DIR="${ZIM_DIR:-/media/usb/content/zim}"
KIWIX_PORT="${KIWIX_PORT:-8080}"
KIWIX_BIN="${KIWIX_BIN:-/usr/local/bin/kiwix-serve}"

# Check for ZIM files
if ! ls "$ZIM_DIR"/*.zim 1>/dev/null 2>&1; then
    echo "No ZIM files found in $ZIM_DIR"
    echo "Download Wikipedia using: python /opt/knowledge-beacon/content-sync/download_wikipedia.py"
    exit 0
fi

# Count ZIM files
ZIM_COUNT=$(ls -1 "$ZIM_DIR"/*.zim 2>/dev/null | wc -l)
echo "Starting Kiwix with $ZIM_COUNT ZIM file(s)"

# Start Kiwix
exec "$KIWIX_BIN" \
    --port="$KIWIX_PORT" \
    --library \
    --address=127.0.0.1 \
    "$ZIM_DIR"/*.zim
