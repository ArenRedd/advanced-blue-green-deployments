"""Unit & integration tests for Blue-Green ECS service, Lambda API, and CodeDeploy hooks."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from apps.lambda_api.handler import lambda_handler as orders_lambda
from lambdas.hooks.post_traffic_hook import lambda_handler as post_hook
from lambdas.hooks.pre_traffic_hook import lambda_handler as pre_hook


class _FakeCodeDeploy:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def put_lifecycle_event_hook_execution_status(self, **kwargs) -> dict:
        self.calls.append(kwargs)
        return {"lifecycleEventHookExecutionId": kwargs["lifecycleEventHookExecutionId"]}


class TestBlueGreenDeployments(unittest.TestCase):
    def test_pre_traffic_hook_succeeds_and_fails(self) -> None:
        cd = _FakeCodeDeploy()
        ok = pre_hook(
            {
                "DeploymentId": "d-100",
                "LifecycleEventHookExecutionId": "exec-1",
                "TargetHealthStatus": 200,
                "TargetReady": True,
            },
            client_factory=lambda _: cd,
        )
        self.assertEqual(ok["status"], "Succeeded")
        self.assertEqual(cd.calls[0]["status"], "Succeeded")

        bad = pre_hook(
            {
                "DeploymentId": "d-101",
                "LifecycleEventHookExecutionId": "exec-2",
                "TargetHealthStatus": 503,
                "TargetReady": False,
            },
            client_factory=lambda _: cd,
        )
        self.assertEqual(bad["status"], "Failed")

    def test_post_traffic_hook_triggers_rollback_on_5xx_spike(self) -> None:
        cd = _FakeCodeDeploy()
        ok = post_hook(
            {
                "DeploymentId": "d-200",
                "LifecycleEventHookExecutionId": "exec-3",
                "ErrorRatePct": 0.1,
                "P95LatencyMs": 45.0,
            },
            client_factory=lambda _: cd,
        )
        self.assertEqual(ok["status"], "Succeeded")

        fail = post_hook(
            {
                "DeploymentId": "d-201",
                "LifecycleEventHookExecutionId": "exec-4",
                "ErrorRatePct": 6.4,
                "P95LatencyMs": 412.0,
            },
            client_factory=lambda _: cd,
        )
        self.assertEqual(fail["status"], "Failed")

    def test_lambda_api_health_and_error(self) -> None:
        ok = orders_lambda({"rawPath": "/health"})
        self.assertEqual(ok["statusCode"], 200)
        self.assertEqual(json.loads(ok["body"])["status"], "ok")

        err = orders_lambda({"rawPath": "/error", "simulate_error": True})
        self.assertEqual(err["statusCode"], 500)

    def test_ecs_node_service_endpoints(self) -> None:
        node_script = r"""
const http = require("http");
const { createServer } = require("./apps/ecs-service/server.js");
const server = createServer();
server.listen(0, "127.0.0.1", async () => {
  const { port } = server.address();
  const get = (p) => new Promise((resolve, reject) => {
    http.get(`http://127.0.0.1:${port}${p}`, (res) => {
      let body = "";
      res.on("data", (c) => body += c);
      res.on("end", () => resolve({ status: res.statusCode, body }));
    }).on("error", reject);
  });
  const h = await get("/health");
  const m = await get("/metrics");
  const e = await get("/error");
  console.log(JSON.stringify({ health: h.status, metricsOk: m.body.includes("http_requests_total"), error: e.status }));
  server.close();
});
"""
        proc = subprocess.run(
            ["node", "-e", node_script],
            cwd=REPO_ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        data = json.loads(proc.stdout.strip())
        self.assertEqual(data["health"], 200)
        self.assertTrue(data["metricsOk"])
        self.assertEqual(data["error"], 500)


if __name__ == "__main__":
    unittest.main()
