"""Shared test fixtures."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest
import yaml

from ir_runner.models import Playbook, PlaybookStep
from ir_runner.context import ExecutionContext


@pytest.fixture
def simple_playbook() -> Playbook:
    """A minimal valid playbook for testing."""
    return Playbook(
        id="test-001",
        name="Test Playbook",
        description="A test playbook",
        steps=[
            PlaybookStep(
                id="step1",
                name="Echo hello",
                action="shell",
                params={"command": "echo hello"},
            ),
            PlaybookStep(
                id="step2",
                name="Echo world",
                action="shell",
                params={"command": "echo world"},
            ),
        ],
        variables={"test_var": "test_value"},
    )


@pytest.fixture
def branching_playbook() -> Playbook:
    """Playbook with on_success branching."""
    return Playbook(
        id="branch-001",
        name="Branching Playbook",
        description="Tests branching logic",
        steps=[
            PlaybookStep(
                id="start",
                name="Start",
                action="shell",
                params={"command": "echo start"},
                on_success="end",
            ),
            PlaybookStep(
                id="middle",
                name="Should be skipped",
                action="shell",
                params={"command": "echo middle"},
            ),
            PlaybookStep(
                id="end",
                name="End",
                action="shell",
                params={"command": "echo end"},
            ),
        ],
    )


@pytest.fixture
def conditional_playbook() -> Playbook:
    """Playbook with conditional steps."""
    return Playbook(
        id="cond-001",
        name="Conditional Playbook",
        description="Tests conditional execution",
        steps=[
            PlaybookStep(
                id="always",
                name="Always runs",
                action="shell",
                params={"command": "echo always"},
            ),
            PlaybookStep(
                id="conditional",
                name="Only if severity is critical",
                action="shell",
                params={"command": "echo critical path"},
                condition="{{ alert.severity }} == critical",
            ),
        ],
    )


@pytest.fixture
def error_playbook() -> Playbook:
    """Playbook with a step that will fail."""
    return Playbook(
        id="err-001",
        name="Error Playbook",
        description="Tests error handling",
        steps=[
            PlaybookStep(
                id="good",
                name="Good step",
                action="shell",
                params={"command": "echo good"},
            ),
            PlaybookStep(
                id="bad",
                name="Bad step",
                action="shell",
                params={"command": "exit 1"},
                continue_on_error=True,
            ),
            PlaybookStep(
                id="after",
                name="After bad step",
                action="shell",
                params={"command": "echo after"},
            ),
        ],
    )


@pytest.fixture
def context() -> ExecutionContext:
    """A pre-populated execution context."""
    return ExecutionContext(
        variables={"host": "ws-pc-001", "user": "labadmin"},
        alert={"source_ip": "198.51.100.1", "severity": "high"},
    )


@pytest.fixture
def playbook_yaml_path(tmp_path: Path) -> Path:
    """Write a sample playbook YAML to a temp file."""
    data = {
        "id": "yaml-001",
        "name": "YAML Test Playbook",
        "description": "Loaded from YAML",
        "severity": "medium",
        "variables": {"var1": "value1"},
        "steps": [
            {
                "id": "s1",
                "name": "Step one",
                "action": "shell",
                "params": {"command": "echo test"},
            },
            {
                "id": "s2",
                "name": "Step two",
                "action": "shell",
                "params": {"command": "echo {{ var1 }}"},
                "continue_on_error": True,
            },
        ],
    }
    path = tmp_path / "test-playbook.yml"
    path.write_text(yaml.dump(data), encoding="utf-8")
    return path
