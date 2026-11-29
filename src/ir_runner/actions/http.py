"""HTTP request action."""

from __future__ import annotations

import json
from typing import Any

import requests

from ir_runner.actions.base import Action
from ir_runner.context import ExecutionContext


class HttpAction(Action):
    """Make an HTTP request."""

    @property
    def name(self) -> str:
        return "http"

    def execute(
        self,
        params: dict[str, Any],
        context: ExecutionContext,
        dry_run: bool = False,
    ) -> str:
        url = str(params.get("url", ""))
        method = str(params.get("method", "GET")).upper()
        headers = params.get("headers", {})
        body = params.get("body")
        expected_status = params.get("expected_status")

        if dry_run:
            msg = f"[DRY RUN] {method} {url}"
            if headers:
                safe_headers = {
                    k: ("***" if "auth" in k.lower() or "token" in k.lower() else v)
                    for k, v in headers.items()
                }
                msg += f"\n  Headers: {safe_headers}"
            if body:
                msg += f"\n  Body: {json.dumps(body)[:200]}"
            return msg

        try:
            response = requests.request(
                method=method,
                url=url,
                headers=headers,
                json=body if isinstance(body, dict) else None,
                data=body if isinstance(body, str) else None,
                timeout=params.get("timeout", 30),
            )

            output = f"HTTP {response.status_code}"
            if response.text:
                output += f"\n{response.text[:500]}"

            if expected_status and response.status_code != expected_status:
                raise RuntimeError(
                    f"Expected status {expected_status}, got {response.status_code}"
                )

            return output
        except requests.RequestException as exc:
            raise RuntimeError(f"HTTP request failed: {exc}")

    def validate_params(self, params: dict[str, Any]) -> list[str]:
        errors = []
        if "url" not in params:
            errors.append("HTTP action requires 'url' parameter")
        method = str(params.get("method", "GET")).upper()
        if method not in ("GET", "POST", "PUT", "DELETE", "PATCH"):
            errors.append(f"Invalid HTTP method: {method}")
        return errors
