#!/usr/bin/env bash
set -e
cd -- "$(dirname -- "$0")"
if ! command -v python3 >/dev/null 2>&1; then
  echo "Install Python 3.11 or newer from https://www.python.org/downloads/."
  exit 1
fi
exec python3 launch.py "$@"
