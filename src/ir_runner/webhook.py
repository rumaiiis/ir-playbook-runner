"""Lightweight SOAR-style webhook receiver for auto-triggering playbooks.

Listens for incoming webhook alerts (JSON payloads) and maps them to
playbooks based on a YAML configuration file. When an alert matches
a configured mapping, the corresponding playbook is executed
automatically via the playbook engine.

Usage:
    ir-runner webhook --port 9090 --playbook-map webhook_map.yml
    ir-runner webhook --port 9090 --playbook-map webhook_map.yml --dry-run
"""

from __future__ import annotations

import json
import logging
import threading
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger("ir_runner.webhook")


@dataclass
class WebhookMapping:
    alert_type: str
    playbook: str
    variables: dict[str, str] = field(default_factory=dict)
    description: str = ""
    enabled: bool = True


@dataclass
class WebhookEvent:
    timestamp: str
    alert_type: str
    playbook: str
    status: str
    source_ip: str = ""
    payload: dict[str, Any] = field(default_factory=dict)
    error: str = ""


def load_webhook_map(path: str | Path) -> list[WebhookMapping]:
    """Load webhook-to-playbook mappings from YAML."""
    path = Path(path)
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)

    mappings = []
    for entry in data.get("mappings", []):
        mappings.append(WebhookMapping(
            alert_type=entry["alert_type"],
            playbook=entry["playbook"],
            variables=entry.get("variables", {}),
            description=entry.get("description", ""),
            enabled=entry.get("enabled", True),
        ))
    return mappings


def find_matching_playbook(
    alert_type: str,
    mappings: list[WebhookMapping],
) -> WebhookMapping | None:
    """Find the first enabled mapping that matches the alert type."""
    alert_lower = alert_type.lower()
    for m in mappings:
        if not m.enabled:
            continue
        if m.alert_type.lower() == alert_lower:
            return m
    return None


def extract_alert_type(payload: dict[str, Any]) -> str:
    """Extract alert type from webhook payload.

    Supports common formats:
    - {"alert_type": "..."}
    - {"type": "..."}
    - {"event": {"type": "..."}}
    - {"alertType": "..."}
    """
    if "alert_type" in payload:
        return str(payload["alert_type"])
    if "alertType" in payload:
        return str(payload["alertType"])
    if "type" in payload:
        return str(payload["type"])
    if "event" in payload and isinstance(payload["event"], dict):
        return str(payload["event"].get("type", ""))
    return ""


def extract_variables(
    payload: dict[str, Any],
    var_map: dict[str, str],
) -> dict[str, str]:
    """Extract variables from payload based on mapping config.

    var_map maps playbook variable names to payload JSON paths:
    {"host_name": "source.hostname", "src_ip": "source.ip"}
    """
    variables = {}
    for var_name, json_path in var_map.items():
        value = _resolve_path(payload, json_path)
        if value is not None:
            variables[var_name] = str(value)
    return variables


def _resolve_path(data: dict[str, Any], path: str) -> Any:
    """Resolve a dot-separated path in a nested dict."""
    parts = path.split(".")
    current = data
    for part in parts:
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return None
    return current


def process_webhook(
    payload: dict[str, Any],
    mappings: list[WebhookMapping],
    playbook_dir: str = "playbooks",
    dry_run: bool = False,
    source_ip: str = "",
) -> WebhookEvent:
    """Process an incoming webhook payload.

    Returns a WebhookEvent with the processing result.
    """
    alert_type = extract_alert_type(payload)
    now = datetime.utcnow().isoformat()

    if not alert_type:
        return WebhookEvent(
            timestamp=now,
            alert_type="unknown",
            playbook="",
            status="rejected",
            source_ip=source_ip,
            payload=payload,
            error="Could not extract alert_type from payload",
        )

    mapping = find_matching_playbook(alert_type, mappings)
    if not mapping:
        return WebhookEvent(
            timestamp=now,
            alert_type=alert_type,
            playbook="",
            status="no_match",
            source_ip=source_ip,
            payload=payload,
            error=f"No playbook mapping found for alert_type: {alert_type}",
        )

    playbook_path = Path(playbook_dir) / mapping.playbook
    if not playbook_path.exists():
        return WebhookEvent(
            timestamp=now,
            alert_type=alert_type,
            playbook=mapping.playbook,
            status="error",
            source_ip=source_ip,
            payload=payload,
            error=f"Playbook not found: {playbook_path}",
        )

    variables = extract_variables(payload, mapping.variables)

    if dry_run:
        logger.info(
            "[DRY RUN] Would trigger %s for alert_type=%s with vars=%s",
            mapping.playbook, alert_type, variables,
        )
        return WebhookEvent(
            timestamp=now,
            alert_type=alert_type,
            playbook=mapping.playbook,
            status="dry_run",
            source_ip=source_ip,
            payload=payload,
        )

    try:
        from ir_runner.engine import PlaybookEngine
        from ir_runner.loader import load_playbook

        pb = load_playbook(str(playbook_path))
        engine = PlaybookEngine(dry_run=False)
        engine.context.variables.update(variables)
        engine.run(pb)

        logger.info(
            "Playbook %s triggered for alert_type=%s",
            mapping.playbook, alert_type,
        )
        return WebhookEvent(
            timestamp=now,
            alert_type=alert_type,
            playbook=mapping.playbook,
            status="executed",
            source_ip=source_ip,
            payload=payload,
        )
    except Exception as exc:
        logger.error("Playbook execution failed: %s", exc)
        return WebhookEvent(
            timestamp=now,
            alert_type=alert_type,
            playbook=mapping.playbook,
            status="error",
            source_ip=source_ip,
            payload=payload,
            error=str(exc),
        )


def create_webhook_app(
    mappings: list[WebhookMapping],
    playbook_dir: str = "playbooks",
    dry_run: bool = False,
) -> Any:
    """Create a Flask app for receiving webhooks.

    Returns the Flask app instance. Requires flask to be installed.
    """
    try:
        from flask import Flask, request, jsonify
    except ImportError:
        raise ImportError("Flask is required for webhook mode: pip install flask")

    app = Flask("ir-webhook")
    event_log: list[dict[str, Any]] = []

    @app.route("/webhook", methods=["POST"])
    def receive_webhook():
        payload = request.get_json(force=True, silent=True) or {}
        source_ip = request.remote_addr or ""

        event = process_webhook(
            payload=payload,
            mappings=mappings,
            playbook_dir=playbook_dir,
            dry_run=dry_run,
            source_ip=source_ip,
        )

        event_dict = {
            "timestamp": event.timestamp,
            "alert_type": event.alert_type,
            "playbook": event.playbook,
            "status": event.status,
            "source_ip": event.source_ip,
            "error": event.error,
        }
        event_log.append(event_dict)

        status_code = 200 if event.status in ("executed", "dry_run") else 400
        return jsonify(event_dict), status_code

    @app.route("/health", methods=["GET"])
    def health():
        return jsonify({
            "status": "ok",
            "mappings": len(mappings),
            "events_processed": len(event_log),
        })

    @app.route("/mappings", methods=["GET"])
    def list_mappings():
        return jsonify({
            "mappings": [
                {
                    "alert_type": m.alert_type,
                    "playbook": m.playbook,
                    "enabled": m.enabled,
                    "description": m.description,
                }
                for m in mappings
            ]
        })

    @app.route("/events", methods=["GET"])
    def list_events():
        return jsonify({"events": event_log[-50:]})

    return app
