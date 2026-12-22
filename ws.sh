#!/bin/sh
# Wrapper so `./ws.sh ...` works from anywhere (the agent dir calls ../ws.sh).
ROOT="$(cd "$(dirname "$0")" && pwd)"
PYTHONPATH="$ROOT" exec python3 -m ws "$@"
