#!/usr/bin/env bash
set -euo pipefail

MODE="${1:---local}"

if [[ "$MODE" == "--local" ]]; then
  echo "[LOCAL] Running Blue-Green ECS + Lambda deployment workflow..."
  python3 "$(dirname "$0")/simulate_blue_green.py" --fast
  echo "[LOCAL] Console state updated at console/data/deployment-state.json"
  exit 0
fi

cd "$(dirname "$0")/../terraform"
terraform init
terraform apply -auto-approve
