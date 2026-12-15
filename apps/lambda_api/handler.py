"""Versioned AWS Lambda backend for Blue-Green alias traffic shifting."""

from __future__ import annotations

import json
import os
from typing import Any


def lambda_handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    """Serve versioned API responses with optional fault injection."""
    version = os.environ.get("LAMBDA_APP_VERSION", "v2.0.0")
    alias = os.environ.get("LAMBDA_ALIAS", "prod")
    path = event.get("rawPath") or event.get("path") or "/health"
    inject_error = bool(event.get("simulate_error")) or path == "/error"

    if inject_error:
        return {
            "statusCode": 500,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps(
                {
                    "status": "error",
                    "version": version,
                    "alias": alias,
                    "error": "Simulated Lambda 5XX spike for CodeDeploy rollback",
                }
            ),
        }

    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(
            {
                "status": "ok",
                "version": version,
                "alias": alias,
                "path": path,
            }
        ),
    }
