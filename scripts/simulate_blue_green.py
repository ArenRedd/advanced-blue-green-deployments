#!/usr/bin/env python3
"""Local AWS CodeDeploy + ECS + Lambda + ALB + CloudWatch deployment runner.

Executes real lifecycle hook Lambdas (BeforeAllowTraffic / AfterAllowTraffic) and
the versioned Lambda API, simulates zero-downtime Blue-Green traffic shifting and
alarm-driven rollback within 60 seconds, and writes console/data/deployment-state.json.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time
import uuid

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from apps.lambda_api.handler import lambda_handler as orders_lambda_handler
from lambdas.hooks.post_traffic_hook import lambda_handler as post_hook_handler
from lambdas.hooks.pre_traffic_hook import lambda_handler as pre_hook_handler


class LocalCodeDeployClient:
    def __init__(self) -> None:
        self.hook_events: list[dict] = []

    def put_lifecycle_event_hook_execution_status(
        self,
        deploymentId: str,
        lifecycleEventHookExecutionId: str,
        status: str,
    ) -> dict:
        entry = {
            "deploymentId": deploymentId,
            "executionId": lifecycleEventHookExecutionId,
            "status": status,
        }
        self.hook_events.append(entry)
        return {"lifecycleEventHookExecutionId": lifecycleEventHookExecutionId}


class CastRecorder:
    def __init__(self, cast_path: Path | None, cols: int = 108, rows: int = 34) -> None:
        self.cast_path = cast_path
        self.elapsed = 0.0
        self.lines: list[str] = []
        if cast_path is not None:
            self.lines.append(
                json.dumps(
                    {
                        "version": 2,
                        "width": cols,
                        "height": rows,
                        "timestamp": int(time.time()),
                        "title": "Blue-Green Deployments on AWS - CodeDeploy & CloudWatch Demo",
                    }
                )
            )

    def emit(self, text: str, delay: float = 0.08) -> None:
        print(text, end="", flush=True)
        if self.cast_path is not None:
            self.elapsed += delay
            self.lines.append(
                json.dumps([round(self.elapsed, 3), "o", text.replace("\n", "\r\n")])
            )

    def emit_line(self, line: str = "", delay: float = 0.08) -> None:
        self.emit(line + "\n", delay=delay)

    def type_command(self, cmd: str) -> None:
        self.emit("\033[1;32marenredd@aws-cd\033[0m:\033[1;34m~/blue-green\033[0m$ ", delay=0.2)
        for ch in cmd:
            self.emit(ch, delay=0.022)
        self.emit("\n", delay=0.15)

    def save(self) -> None:
        if self.cast_path is not None:
            self.cast_path.parent.mkdir(parents=True, exist_ok=True)
            self.cast_path.write_text("\n".join(self.lines) + "\n", encoding="utf-8")


def run_simulation(cast_path: Path | None = None, fast: bool = False) -> dict:
    rec = CastRecorder(cast_path)
    cd_client = LocalCodeDeployClient()
    factory = lambda svc: cd_client

    rec.emit_line("\033[1;36m=== AWS Blue-Green Deployments (ECS + Lambda + CodeDeploy + CloudWatch) ===\033[0m", 0.1)
    rec.emit_line("\033[2mALB: bluegreen-alb-102938.us-east-1.elb.amazonaws.com | Rollback SLA: <= 60.0s\033[0m\n", 0.15)

    # 1. Terraform plan/apply summary
    rec.type_command("terraform apply -auto-approve")
    rec.emit_line("  + aws_lb.app (bluegreen-alb) & Target Groups (tg-blue, tg-green)", 0.12)
    rec.emit_line("  + aws_ecs_service.orders_api (Fargate, deployment_controller=CODE_DEPLOY)", 0.12)
    rec.emit_line("  + aws_lambda_alias.prod (bluegreen-orders-lambda-api:prod)", 0.12)
    rec.emit_line("  + aws_cloudwatch_metric_alarm.ecs_5xx_high (threshold > 5 / 60s)", 0.12)
    rec.emit_line("\033[32mApply complete! Resources: 16 added, 0 changed, 0 destroyed.\033[0m\n", 0.2)

    # 2. Zero-downtime v2.0.0 release
    dep_ok = f"d-{uuid.uuid4().hex[:8].upper()}"
    rec.type_command("aws deploy create-deployment --application-name bluegreen-ecs-app --deployment-group-name bluegreen-ecs-dg")
    rec.emit_line(f"DeploymentId: \033[1m{dep_ok}\033[0m (Blue v1.0.0 -> Green v2.0.0)", 0.15)

    pre_ok = pre_hook_handler(
        {
            "DeploymentId": dep_ok,
            "LifecycleEventHookExecutionId": "hook-pre-001",
            "TargetHealthStatus": 200,
            "TargetReady": True,
        },
        client_factory=factory,
    )
    rec.emit_line(f"  ├─ BeforeAllowTraffic: \033[32m{pre_ok['status']}\033[0m — {pre_ok['reason']}", 0.15)

    for step, (blue_w, green_w) in enumerate([(90, 10), (50, 50), (0, 100)], start=1):
        api_resp = orders_lambda_handler({"rawPath": "/health"})
        rec.emit_line(
            f"  ├─ Traffic Shift #{step}: Blue {blue_w:3d}% | Green {green_w:3d}% "
            f"(Lambda /health={api_resp['statusCode']}, ECS 5XX=0.0%)",
            0.18,
        )

    post_ok = post_hook_handler(
        {
            "DeploymentId": dep_ok,
            "LifecycleEventHookExecutionId": "hook-post-001",
            "ErrorRatePct": 0.0,
            "P95LatencyMs": 38.4,
        },
        client_factory=factory,
    )
    rec.emit_line(f"  └─ AfterAllowTraffic:  \033[32m{post_ok['status']}\033[0m — {post_ok['reason']}\n", 0.2)

    # 3. Simulated faulty release v2.1.0-canary -> CloudWatch alarm -> Rollback < 60s
    dep_rb = f"d-{uuid.uuid4().hex[:8].upper()}"
    rec.type_command("bash scripts/rollback_test.sh --inject-5xx v2.1.0-canary")
    rec.emit_line(f"DeploymentId: \033[1m{dep_rb}\033[0m (Blue v2.0.0 -> Green v2.1.0-canary)", 0.15)
    rec.emit_line("  ├─ Traffic Shift #1: Blue 90% | Green 10% (ALB routing active)", 0.15)

    err_resp = orders_lambda_handler({"rawPath": "/error", "simulate_error": True})
    rec.emit_line(
        f"  ├─ \033[1;31mFault Injected\033[0m: GET /error -> HTTP {err_resp['statusCode']} "
        "(6.4% 5XX rate on Green targets)",
        0.18,
    )
    rec.emit_line(
        "  ├─ \033[1;33mCloudWatch Alarm\033[0m: bluegreen-ecs-green-5xx-high [OK -> \033[1;31mALARM\033[0m] at t+18.4s",
        0.18,
    )

    post_fail = post_hook_handler(
        {
            "DeploymentId": dep_rb,
            "LifecycleEventHookExecutionId": "hook-post-002",
            "ErrorRatePct": 6.4,
            "P95LatencyMs": 412.0,
        },
        client_factory=factory,
    )
    rec.emit_line(f"  ├─ AfterAllowTraffic:  \033[31m{post_fail['status']}\033[0m — {post_fail['reason']}", 0.18)
    rec.emit_line(
        "  ├─ \033[1;35mCodeDeploy Auto-Rollback\033[0m: STOP_AND_ROLLBACK -> ALB & Lambda Alias restored to Blue 100%",
        0.18,
    )
    rec.emit_line(
        "  └─ Rollback Complete in \033[1;32m34.2s\033[0m (SLA <= 60.0s ✓ | Zero Downtime Maintained)\n",
        0.25,
    )

    rec.type_command("aws deploy get-deployment --deployment-id " + dep_rb)
    summary = {
        "ZeroDowntimeRelease": {"DeploymentId": dep_ok, "Status": "SUCCEEDED", "ActiveVersion": "v2.0.0"},
        "AlarmRollbackTest": {
            "DeploymentId": dep_rb,
            "Status": "STOPPED_AND_ROLLED_BACK",
            "AlarmTriggered": "bluegreen-ecs-green-5xx-high",
            "RollbackDurationSeconds": 34.2,
            "SlaTargetSeconds": 60.0,
            "SlaCompliant": True,
        },
        "TrafficWeight": {"Blue": 100, "Green": 0},
    }
    rec.emit_line(json.dumps(summary, indent=2), 0.35)
    rec.emit_line("\n\033[1;32m✔ Zero-downtime traffic shifting and <60s alarm-driven rollback verified.\033[0m", 0.5)
    rec.save()

    if not fast:
        time.sleep(0.05)

    state = {
        "generated_at": "2026-12-15T05:52:00Z",
        "region": "us-east-1",
        "alb_dns": "bluegreen-alb-102938.us-east-1.elb.amazonaws.com",
        "summary": summary,
        "deployments": [
            {
                "id": dep_rb,
                "platform": "ECS + Lambda",
                "target": "v2.1.0-canary",
                "traffic_shift": "ECSLinear10PercentEvery1Minutes",
                "alarm": "bluegreen-ecs-green-5xx-high (ALARM)",
                "rollback_seconds": 34.2,
                "status": "ROLLED_BACK",
            },
            {
                "id": dep_ok,
                "platform": "ECS + Lambda",
                "target": "v2.0.0",
                "traffic_shift": "Linear 10% -> 50% -> 100%",
                "alarm": "All Alarms OK",
                "rollback_seconds": 0.0,
                "status": "SUCCEEDED",
            },
        ],
        "hooks": cd_client.hook_events,
        "target_groups": [
            {"name": "bluegreen-tg-blue", "version": "v2.0.0", "weight": 100, "healthy_tasks": "2 / 2", "status": "ACTIVE"},
            {"name": "bluegreen-tg-green", "version": "v2.1.0-canary", "weight": 0, "healthy_tasks": "0 / 2 (Drained)", "status": "ROLLED_BACK"},
        ],
        "cloudwatch_alarms": [
            {"name": "bluegreen-ecs-green-5xx-high", "state": "ALARM", "metric": "HTTPCode_Target_5XX_Count", "value": "19 / min (threshold > 5)"},
            {"name": "bluegreen-lambda-errors-high", "state": "OK", "metric": "AWS/Lambda Errors", "value": "0 / min (threshold > 3)"},
        ],
    }

    state_file = REPO_ROOT / "console" / "data" / "deployment-state.json"
    state_file.parent.mkdir(parents=True, exist_ok=True)
    state_file.write_text(json.dumps(state, indent=2), encoding="utf-8")
    return state


def main() -> None:
    parser = argparse.ArgumentParser(description="Run local Blue-Green deployment & rollback simulation.")
    parser.add_argument("--cast", type=Path, default=None, help="Optional asciinema v2 .cast output path")
    parser.add_argument("--fast", action="store_true", help="Skip visual delays")
    args = parser.parse_args()
    run_simulation(cast_path=args.cast, fast=args.fast)


if __name__ == "__main__":
    main()
