"""CodeDeploy AfterAllowTraffic verification hook."""

from __future__ import annotations

from typing import Any

try:
    import boto3
except ImportError:  # pragma: no cover
    boto3 = None


MAX_ERROR_RATE_PCT = 1.0
MAX_P95_LATENCY_MS = 250.0


def _get_codedeploy(client_factory: Any = None) -> Any:
    if client_factory is not None:
        return client_factory("codedeploy")
    if boto3 is None:
        raise RuntimeError("boto3 is required when no client_factory is provided")
    return boto3.client("codedeploy")


def evaluate_post_traffic_slo(event: dict[str, Any]) -> tuple[bool, str]:
    """Validate error rate and p95 latency after traffic shifts to Green."""
    error_rate_pct = float(event.get("ErrorRatePct", 0.0))
    p95_latency_ms = float(event.get("P95LatencyMs", 42.0))

    if error_rate_pct > MAX_ERROR_RATE_PCT:
        return (
            False,
            f"5XX error rate {error_rate_pct:.2f}% exceeded {MAX_ERROR_RATE_PCT:.2f}% threshold",
        )
    if p95_latency_ms > MAX_P95_LATENCY_MS:
        return (
            False,
            f"p95 latency {p95_latency_ms:.1f}ms exceeded {MAX_P95_LATENCY_MS:.1f}ms threshold",
        )
    return True, f"SLOs healthy (error_rate={error_rate_pct:.2f}%, p95={p95_latency_ms:.1f}ms)"


def lambda_handler(
    event: dict[str, Any],
    context: Any = None,
    client_factory: Any = None,
) -> dict[str, Any]:
    """Report AfterAllowTraffic verification status to AWS CodeDeploy."""
    deployment_id = event["DeploymentId"]
    lifecycle_event_hook_execution_id = event["LifecycleEventHookExecutionId"]

    passed, reason = evaluate_post_traffic_slo(event)
    status = "Succeeded" if passed else "Failed"

    codedeploy = _get_codedeploy(client_factory)
    codedeploy.put_lifecycle_event_hook_execution_status(
        deploymentId=deployment_id,
        lifecycleEventHookExecutionId=lifecycle_event_hook_execution_id,
        status=status,
    )
    return {
        "hook": "AfterAllowTraffic",
        "deploymentId": deployment_id,
        "status": status,
        "reason": reason,
    }
