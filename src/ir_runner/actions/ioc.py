"""IOC operations: block IPs, look up indicators."""

from __future__ import annotations

import json
import os
from typing import Any

import requests

from ir_runner.actions.base import Action
from ir_runner.context import ExecutionContext


class BlockIpAction(Action):
    """Block an IP address via a firewall API."""

    @property
    def name(self) -> str:
        return "ioc.block_ip"

    def execute(
        self,
        params: dict[str, Any],
        context: ExecutionContext,
        dry_run: bool = False,
    ) -> str:
        ip = str(params.get("ip", ""))
        firewall_api = str(params.get("firewall_api", ""))
        api_key = str(params.get("api_key", ""))

        if dry_run:
            return f"[DRY RUN] Would block IP {ip} via {firewall_api}"

        resp = requests.post(
            firewall_api,
            json={"action": "block", "ip": ip},
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=15,
        )
        return f"Block IP {ip}: HTTP {resp.status_code}"

    def validate_params(self, params: dict[str, Any]) -> list[str]:
        errors = []
        if "ip" not in params:
            errors.append("block_ip requires 'ip' parameter")
        if "firewall_api" not in params:
            errors.append("block_ip requires 'firewall_api' parameter")
        return errors


class LookupIpAction(Action):
    """Look up an IP in AbuseIPDB."""

    @property
    def name(self) -> str:
        return "ioc.lookup_ip"

    def execute(
        self,
        params: dict[str, Any],
        context: ExecutionContext,
        dry_run: bool = False,
    ) -> str:
        ip = str(params.get("ip", ""))
        api_key = os.environ.get("ABUSEIPDB_API_KEY", "")

        if dry_run:
            return f"[DRY RUN] Would look up IP {ip} in AbuseIPDB"

        if not api_key:
            return f"AbuseIPDB lookup skipped for {ip}: ABUSEIPDB_API_KEY not set"

        resp = requests.get(
            "https://api.abuseipdb.com/api/v2/check",
            params={"ipAddress": ip},
            headers={"Key": api_key, "Accept": "application/json"},
            timeout=15,
        )
        data = resp.json().get("data", {})
        score = data.get("abuseConfidenceScore", "unknown")
        return f"AbuseIPDB: {ip} confidence score {score}"

    def validate_params(self, params: dict[str, Any]) -> list[str]:
        errors = []
        if "ip" not in params:
            errors.append("lookup_ip requires 'ip' parameter")
        return errors


class LookupHashAction(Action):
    """Look up a file hash in VirusTotal."""

    @property
    def name(self) -> str:
        return "ioc.lookup_hash"

    def execute(
        self,
        params: dict[str, Any],
        context: ExecutionContext,
        dry_run: bool = False,
    ) -> str:
        file_hash = str(params.get("hash", ""))
        api_key = os.environ.get("VT_API_KEY", "")

        if dry_run:
            return f"[DRY RUN] Would look up hash {file_hash} in VirusTotal"

        if not api_key:
            return f"VT lookup skipped for {file_hash}: VT_API_KEY not set"

        resp = requests.get(
            f"https://www.virustotal.com/api/v3/files/{file_hash}",
            headers={"x-apikey": api_key},
            timeout=15,
        )
        if resp.status_code == 200:
            stats = resp.json().get("data", {}).get("attributes", {}).get("last_analysis_stats", {})
            return f"VT: {file_hash} -- malicious: {stats.get('malicious', 0)}, undetected: {stats.get('undetected', 0)}"
        return f"VT lookup for {file_hash}: HTTP {resp.status_code}"
