# Rollback & Validation Guide

## Automated Rollback Triggers

| Alarm | Namespace / Metric | Threshold | Action | Target Recovery |
|---|---|---|---|---|
| `bluegreen-ecs-green-5xx-high` | `AWS/ApplicationELB` `HTTPCode_Target_5XX_Count` | `> 5` in 60s | `STOP_AND_ROLLBACK` to Blue TG | `<= 60.0s` |
| `bluegreen-lambda-errors-high` | `AWS/Lambda` `Errors` | `> 3` in 60s | `STOP_AND_ROLLBACK` to Blue Alias | `<= 60.0s` |

## Local Verification Commands

```bash
# Run full Blue-Green + Rollback simulation
python3 scripts/simulate_blue_green.py

# Run Python & Node.js unit tests
python3 -m unittest discover -s tests -v
```
