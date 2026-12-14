#!/bin/sh
# Download the Freerouting jar used by scripts/build.py --route (needs Java 21+, e.g. brew install openjdk).
set -e
DIR="$(cd "$(dirname "$0")/.." && pwd)/tools/freerouting"
mkdir -p "$DIR"
curl -L -o "$DIR/freerouting-2.6.0.jar" \
  https://github.com/freerouting/freerouting/releases/download/v2.6.0/freerouting-2.6.0.jar
