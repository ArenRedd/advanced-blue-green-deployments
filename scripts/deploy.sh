#!/usr/bin/env bash
set -euo pipefail

MODE="${1:---mock}"

if [[ "$MODE" == "--mock" ]]; then
  echo "[MOCK MODE] Running Blue-Green ECS + Lambda deployment simulation..."
  python3 "$(dirname "$0")/simulate_blue_green.py" --fast
  echo "[MOCK MODE] Console state updated at console/data/deployment-state.json"
  exit 0
fi

cd "$(dirname "$0")/../terraform"
terraform init
terraform apply -auto-approve
