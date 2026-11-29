"""Indicator enrichment actions."""

from __future__ import annotations

import os
from typing import Any

import requests

from ir_runner.actions.base import Action
from ir_runner.context import ExecutionContext


class VtLookupAction(Action):
    """Look up an indicator in VirusTotal."""

    @property
    def name(self) -> str:
        return "enrich.vt_lookup"

    def execute(
        self,
        params: dict[str, Any],
        context: ExecutionContext,
        dry_run: bool = False,
    ) -> str:
        indicator = str(params.get("indicator", params.get("hash", params.get("domain", ""))))
        api_key = os.environ.get("VT_API_KEY", "")

        if dry_run:
            return f"[DRY RUN] Would look up '{indicator}' in VirusTotal"

        if not api_key:
            return f"VT lookup skipped: VT_API_KEY not set"

        resp = requests.get(
            f"https://www.virustotal.com/api/v3/search",
            params={"query": indicator},
            headers={"x-apikey": api_key},
            timeout=15,
        )
        return f"VT lookup for '{indicator}': HTTP {resp.status_code}"


class AbuseipdbLookupAction(Action):
    """Look up an IP in AbuseIPDB."""

    @property
    def name(self) -> str:
        return "enrich.abuseipdb_lookup"

    def execute(
        self,
        params: dict[str, Any],
        context: ExecutionContext,
        dry_run: bool = False,
    ) -> str:
        ip = str(params.get("ip", ""))

        if dry_run:
            return f"[DRY RUN] Would look up IP {ip} in AbuseIPDB"

        api_key = os.environ.get("ABUSEIPDB_API_KEY", "")
        if not api_key:
            return f"AbuseIPDB lookup skipped: ABUSEIPDB_API_KEY not set"

        resp = requests.get(
            "https://api.abuseipdb.com/api/v2/check",
            params={"ipAddress": ip},
            headers={"Key": api_key, "Accept": "application/json"},
            timeout=15,
        )
        data = resp.json().get("data", {})
        score = data.get("abuseConfidenceScore", "unknown")
        return f"AbuseIPDB: {ip} score {score}"


class UrlhausLookupAction(Action):
    """Look up a URL in URLhaus."""

    @property
    def name(self) -> str:
        return "enrich.urlhaus_lookup"

    def execute(
        self,
        params: dict[str, Any],
        context: ExecutionContext,
        dry_run: bool = False,
    ) -> str:
        url = str(params.get("url", ""))

        if dry_run:
            return f"[DRY RUN] Would look up URL in URLhaus: {url}"

        try:
            resp = requests.post(
                "https://urlhaus-api.abuse.ch/v1/url/",
                data={"url": url},
                timeout=15,
            )
            data = resp.json()
            status = data.get("query_status", "unknown")
            if status == "no_results":
                return f"URLhaus: {url} not found in database"
            threat = data.get("threat", "unknown")
            return f"URLhaus: {url} -- status: {status}, threat: {threat}"
        except requests.RequestException as exc:
            return f"URLhaus lookup failed: {exc}"
