#!/usr/bin/env bash
set -euo pipefail

echo "Triggering CloudWatch 5XX alarm simulation against Green target..."
python3 "$(dirname "$0")/simulate_blue_green.py" --fast
