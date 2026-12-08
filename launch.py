"""Portable launcher: run directly from an extracted source ZIP."""
import sys

if sys.version_info < (3, 11):
    print("Economy Studio requires Python 3.11 or newer. Install Python from https://www.python.org/downloads/.", file=sys.stderr)
    raise SystemExit(1)

from studio import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
