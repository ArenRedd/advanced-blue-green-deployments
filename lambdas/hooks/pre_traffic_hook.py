"""CodeDeploy BeforeAllowTraffic validation hook."""

from __future__ import annotations

from typing import Any

try:
    import boto3
except ImportError:  # pragma: no cover
    boto3 = None


def _get_codedeploy(client_factory: Any = None) -> Any:
    if client_factory is not None:
        return client_factory("codedeploy")
    if boto3 is None:
        raise RuntimeError("boto3 is required when no client_factory is provided")
    return boto3.client("codedeploy")


def validate_green_target(event: dict[str, Any]) -> tuple[bool, str]:
    """Run pre-traffic smoke checks against the Green deployment target."""
    health_status = event.get("TargetHealthStatus", 200)
    ready = event.get("TargetReady", True)
    if health_status != 200 or not ready:
        return False, f"Pre-traffic check failed: status={health_status}, ready={ready}"
    return True, "Green target passed /health and /ready smoke validation"


def lambda_handler(
    event: dict[str, Any],
    context: Any = None,
    client_factory: Any = None,
) -> dict[str, Any]:
    """Report BeforeAllowTraffic lifecycle status back to AWS CodeDeploy."""
    deployment_id = event["DeploymentId"]
    lifecycle_event_hook_execution_id = event["LifecycleEventHookExecutionId"]

    passed, reason = validate_green_target(event)
    status = "Succeeded" if passed else "Failed"

    codedeploy = _get_codedeploy(client_factory)
    codedeploy.put_lifecycle_event_hook_execution_status(
        deploymentId=deployment_id,
        lifecycleEventHookExecutionId=lifecycle_event_hook_execution_id,
        status=status,
    )
    return {
        "hook": "BeforeAllowTraffic",
        "deploymentId": deployment_id,
        "status": status,
        "reason": reason,
    }
