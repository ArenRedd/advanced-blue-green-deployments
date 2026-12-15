# Advanced Blue-Green Deployments — System Architecture

> Companion document to the interactive explorer in [`architecture.html`](architecture.html).

## 1. Component Map (8 Components)

| Component | Module / IaC | Role |
| --- | --- | --- |
| **Pipeline & ECR** | `codedeploy/appspec-*.yml`, `taskdef.json` | Stores multi-version container images (`v1.0.0` / `v2.0.0`), ECS task definitions, and CodeDeploy AppSpecs |
| **ALB Weighted Router** | `terraform/vpc_alb.tf` | Balances live production traffic dynamically between `bluegreen-tg-blue` and `bluegreen-tg-green` |
| **Validation Hooks** | `lambdas/hooks/pre_traffic_hook.py`, `post_traffic_hook.py` | Runs `BeforeAllowTraffic` & `AfterAllowTraffic` smoke and SLO error-rate checks via CodeDeploy callbacks |
| **AWS CodeDeploy** | `terraform/codedeploy.tf` | Coordinates unified Blue-Green rollouts (`ECSLinear10PercentEvery1Minutes`, `LambdaLinear10PercentEvery1Minute`) & auto-rollback |
| **ECS Fargate Service** | `terraform/ecs.tf`, `apps/ecs-service/server.js` | Express API serving `/health`, `/ready`, Prometheus `/metrics`, and fault-injection `/error` on `:8080` |
| **Lambda API (:prod)** | `terraform/lambda.tf`, `apps/lambda_api/handler.py` | Versioned serverless orders handler with alias-weighted canary shifting |
| **CloudWatch Alarms** | `terraform/cloudwatch.tf` | Monitors ALB `HTTPCode_Target_5XX_Count > 5/min` and Lambda `Errors > 3/min` |
| **SNS & Auto-Rollback** | `Deployment Alerts` + `STOP_ON_ALARM` | Fires instant `DEPLOYMENT_STOP_ON_ALARM` rollback restoring 100% Blue traffic under `< 60s` SLA |

## 2. Rollout vs Rollback Paths

1. **Zero-Downtime Linear Shift**: Pre-traffic hook passes -> Green ECS + Lambda tasks verify -> traffic shifts `10% -> 50% -> 100%` -> Post-traffic SLO verification succeeds.
2. **Alarm-Driven Rollback (`< 60s`)**: Elevated 5XX / Lambda errors trigger `ecs-green-5xx-high` `ALARM` -> CodeDeploy immediately halts canary and reverts 100% weights back to Blue (`34.2s` measured recovery).
