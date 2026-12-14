#!/bin/sh
# Run Freerouting headless on routing/desk-lamp-pcb.dsn -> routing/desk-lamp-pcb.ses
# Usage: scripts/run_freerouting.sh [max_passes]
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
JAVA="${JAVA:-/opt/homebrew/opt/openjdk/bin/java}"
JAR="${FREEROUTING_JAR:-$ROOT/tools/freerouting/freerouting-2.6.0.jar}"
PASSES="${1:-40}"
"$JAVA" -Djava.awt.headless=true -jar "$JAR" \
    -de "$ROOT/routing/desk-lamp-pcb.dsn" -do "$ROOT/routing/desk-lamp-pcb.ses" \
    -mp "$PASSES" --gui.enabled=false > "$ROOT/routing/freerouting.log" 2>&1
tail -20 "$ROOT/routing/freerouting.log"
