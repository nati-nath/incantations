#!/bin/sh
# Serve Ritual on this computer and print the address. Stop with Ctrl+C.
cd "$(dirname "$0")"
PORT="${1:-8931}"
echo "Ritual is at http://localhost:$PORT/  (open it in Chrome or Safari; on a phone-sized window it looks as on the iPhone)"
exec python3 -m http.server "$PORT" --bind 127.0.0.1
