fjroutr#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
exec hermes --in "$(pwd)" --skills ig-creator,google-flow-omni,persian-writing "$@"
