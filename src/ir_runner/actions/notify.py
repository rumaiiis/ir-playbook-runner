"""Notification actions for Slack, Email, and Teams."""

from __future__ import annotations

import json
import smtplib
from email.mime.text import MIMEText
from typing import Any

import requests

from ir_runner.actions.base import Action
from ir_runner.context import ExecutionContext


class SlackNotifyAction(Action):
    """Send a Slack notification via incoming webhook."""

    @property
    def name(self) -> str:
        return "notify.slack"

    def execute(
        self,
        params: dict[str, Any],
        context: ExecutionContext,
        dry_run: bool = False,
    ) -> str:
        webhook_url = str(params.get("webhook_url", ""))
        message = str(params.get("message", ""))
        channel = params.get("channel")

        if dry_run:
            msg = f"[DRY RUN] Slack notification to webhook"
            if channel:
                msg += f" (channel: {channel})"
            msg += f"\n  Message: {message[:200]}"
            return msg

        payload: dict[str, Any] = {"text": message}
        if channel:
            payload["channel"] = channel

        resp = requests.post(webhook_url, json=payload, timeout=10)
        return f"Slack notification sent (HTTP {resp.status_code})"

    def validate_params(self, params: dict[str, Any]) -> list[str]:
        errors = []
        if "webhook_url" not in params:
            errors.append("Slack action requires 'webhook_url' parameter")
        if "message" not in params:
            errors.append("Slack action requires 'message' parameter")
        return errors


class EmailNotifyAction(Action):
    """Send an email notification via SMTP."""

    @property
    def name(self) -> str:
        return "notify.email"

    def execute(
        self,
        params: dict[str, Any],
        context: ExecutionContext,
        dry_run: bool = False,
    ) -> str:
        smtp_host = str(params.get("smtp_host", "localhost"))
        smtp_port = int(params.get("smtp_port", 25))
        from_addr = str(params.get("from_addr", ""))
        to_addrs = params.get("to_addrs", [])
        subject = str(params.get("subject", ""))
        body = str(params.get("body", ""))

        if isinstance(to_addrs, str):
            to_addrs = [to_addrs]

        if dry_run:
            return (
                f"[DRY RUN] Email via {smtp_host}:{smtp_port}\n"
                f"  From: {from_addr}\n"
                f"  To: {', '.join(to_addrs)}\n"
                f"  Subject: {subject}\n"
                f"  Body: {body[:200]}"
            )

        msg = MIMEText(body)
        msg["Subject"] = subject
        msg["From"] = from_addr
        msg["To"] = ", ".join(to_addrs)

        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.send_message(msg)

        return f"Email sent to {', '.join(to_addrs)}"

    def validate_params(self, params: dict[str, Any]) -> list[str]:
        errors = []
        if "from_addr" not in params:
            errors.append("Email action requires 'from_addr' parameter")
        if "to_addrs" not in params:
            errors.append("Email action requires 'to_addrs' parameter")
        if "subject" not in params:
            errors.append("Email action requires 'subject' parameter")
        return errors


class TeamsNotifyAction(Action):
    """Send a Microsoft Teams notification via incoming webhook."""

    @property
    def name(self) -> str:
        return "notify.teams"

    def execute(
        self,
        params: dict[str, Any],
        context: ExecutionContext,
        dry_run: bool = False,
    ) -> str:
        webhook_url = str(params.get("webhook_url", ""))
        message = str(params.get("message", ""))

        if dry_run:
            return f"[DRY RUN] Teams notification to webhook\n  Message: {message[:200]}"

        payload = {"text": message}
        resp = requests.post(webhook_url, json=payload, timeout=10)
        return f"Teams notification sent (HTTP {resp.status_code})"

    def validate_params(self, params: dict[str, Any]) -> list[str]:
        errors = []
        if "webhook_url" not in params:
            errors.append("Teams action requires 'webhook_url' parameter")
        if "message" not in params:
            errors.append("Teams action requires 'message' parameter")
        return errors
