#!/bin/bash
#
# Knowledge Beacon - Calibre-Web Server Wrapper
# Serves ebooks via Calibre-Web
#

set -e

CALIBRE_PORT="${CALIBRE_PORT:-8083}"
CALIBRE_DIR="${CALIBRE_DIR:-/opt/calibre-web}"
BOOKS_DIR="${BOOKS_DIR:-/media/usb/content/books}"

# Check if Calibre-Web is installed
if [[ ! -d "$CALIBRE_DIR" ]]; then
    echo "Calibre-Web not installed at $CALIBRE_DIR"
    echo "Install with: pip install calibreweb"
    exit 0
fi

# Ensure books directory exists
mkdir -p "$BOOKS_DIR"

# Start Calibre-Web
cd "$CALIBRE_DIR"
exec python -m cps \
    --port="$CALIBRE_PORT" \
    --host=127.0.0.1
