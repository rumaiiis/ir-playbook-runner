"""Load and parse playbook YAML files."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from ir_runner.models import Playbook, PlaybookStep


def load_playbook(path: str | Path) -> Playbook:
    """Load a playbook from a YAML file."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Playbook not found: {path}")

    with open(path) as f:
        raw = yaml.safe_load(f)

    if not isinstance(raw, dict):
        raise ValueError(f"Playbook must be a YAML mapping, got {type(raw).__name__}")

    return _parse_playbook(raw)


def _parse_playbook(raw: dict[str, Any]) -> Playbook:
    """Parse raw YAML dict into a Playbook object."""
    if "name" not in raw:
        raise ValueError("Playbook missing required field: name")
    if "steps" not in raw or not raw["steps"]:
        raise ValueError("Playbook missing required field: steps")

    steps = [_parse_step(s) for s in raw["steps"]]

    return Playbook(
        id=raw.get("id", ""),
        name=raw["name"],
        description=raw.get("description", ""),
        version=str(raw.get("version", "1.0")),
        author=raw.get("author", ""),
        severity=raw.get("severity", "medium"),
        mitre_techniques=raw.get("mitre_techniques", []),
        variables=raw.get("variables", {}),
        steps=steps,
        tags=raw.get("tags", []),
    )


def _parse_step(raw: dict[str, Any]) -> PlaybookStep:
    """Parse a raw step dict into a PlaybookStep."""
    if "id" not in raw:
        raise ValueError("Step missing required field: id")
    if "name" not in raw:
        raise ValueError(f"Step '{raw['id']}' missing required field: name")
    if "action" not in raw:
        raise ValueError(f"Step '{raw['id']}' missing required field: action")

    return PlaybookStep(
        id=raw["id"],
        name=raw["name"],
        action=raw["action"],
        params=raw.get("params", {}),
        on_success=raw.get("on_success"),
        on_failure=raw.get("on_failure"),
        condition=raw.get("condition"),
        timeout=raw.get("timeout", 60),
        continue_on_error=raw.get("continue_on_error", False),
    )
