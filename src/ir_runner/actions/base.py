"""Base action class."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from ir_runner.context import ExecutionContext


class Action(ABC):
    """Abstract base for all playbook actions."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Action identifier."""

    @abstractmethod
    def execute(
        self,
        params: dict[str, Any],
        context: ExecutionContext,
        dry_run: bool = False,
    ) -> str:
        """Execute the action and return output text."""

    def validate_params(self, params: dict[str, Any]) -> list[str]:
        """Validate action parameters. Return list of error messages."""
        return []
