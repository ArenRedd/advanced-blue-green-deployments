# Architecture Overview

## Dual-Compute Blue-Green Architecture

1. **ECS (Fargate) + Application Load Balancer**
   - Two target groups (`bluegreen-tg-blue` and `bluegreen-tg-green`) sit behind the ALB HTTP listener.
   - CodeDeploy shifts production traffic linearly (`CodeDeployDefault.ECSLinear10PercentEvery1Minutes`) while preserving Blue tasks for instant rollback.
2. **AWS Lambda + Alias Traffic Shifting**
   - `bluegreen-orders-lambda-api` uses a `prod` alias weighted across immutable published versions (`v1` / `v2`) via `CodeDeployDefault.LambdaLinear10PercentEvery1Minute`.
3. **Lifecycle Validation Hooks**
   - `BeforeAllowTraffic`: Executes `lambdas/hooks/pre_traffic_hook.py` against `/health` and `/ready` before user traffic reaches Green.
   - `AfterAllowTraffic`: Executes `lambdas/hooks/post_traffic_hook.py` to enforce error rate (`<= 1.0%`) and p95 latency (`<= 250ms`) SLOs.
4. **CloudWatch Alarm-Driven Rollback (< 60s)**
   - `bluegreen-ecs-green-5xx-high` and `bluegreen-lambda-errors-high` are bound to CodeDeploy `alarm_configuration` and `auto_rollback_configuration` (`DEPLOYMENT_STOP_ON_ALARM`), shifting 100% of traffic back to Blue within 60 seconds when anomalies occur.
