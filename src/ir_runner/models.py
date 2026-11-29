"""Data models for playbook runner."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional


@dataclass
class PlaybookStep:
    """Single step in a playbook."""

    id: str
    name: str
    action: str
    params: dict[str, Any] = field(default_factory=dict)
    on_success: Optional[str] = None
    on_failure: Optional[str] = None
    condition: Optional[str] = None
    timeout: int = 60
    continue_on_error: bool = False


@dataclass
class Playbook:
    """Incident response playbook definition."""

    id: str
    name: str
    description: str
    steps: list[PlaybookStep]
    version: str = "1.0"
    author: str = ""
    severity: str = "medium"
    mitre_techniques: list[str] = field(default_factory=list)
    variables: dict[str, Any] = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)


@dataclass
class StepResult:
    """Result of executing a single playbook step."""

    step_id: str
    step_name: str
    action: str
    status: str  # success, failed, skipped, dry_run
    output: str = ""
    error: Optional[str] = None
    started_at: datetime = field(default_factory=datetime.utcnow)
    duration_ms: int = 0


@dataclass
class RunResult:
    """Result of a full playbook run."""

    playbook_name: str
    run_id: str
    started_at: datetime
    completed_at: datetime
    status: str  # completed, failed, aborted
    step_results: list[StepResult] = field(default_factory=list)
    variables: dict[str, Any] = field(default_factory=dict)

    @property
    def duration_ms(self) -> int:
        delta = self.completed_at - self.started_at
        return int(delta.total_seconds() * 1000)

    @property
    def steps_passed(self) -> int:
        return sum(1 for r in self.step_results if r.status in ("success", "dry_run"))

    @property
    def steps_failed(self) -> int:
        return sum(1 for r in self.step_results if r.status == "failed")

    @property
    def steps_skipped(self) -> int:
        return sum(1 for r in self.step_results if r.status == "skipped")
