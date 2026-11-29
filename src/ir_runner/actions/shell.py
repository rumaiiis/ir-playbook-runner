"""Shell command action."""

from __future__ import annotations

import subprocess
from typing import Any

from ir_runner.actions.base import Action
from ir_runner.context import ExecutionContext


class ShellAction(Action):
    """Execute a shell command."""

    @property
    def name(self) -> str:
        return "shell"

    def execute(
        self,
        params: dict[str, Any],
        context: ExecutionContext,
        dry_run: bool = False,
    ) -> str:
        command = str(params.get("command", ""))
        working_dir = params.get("working_dir")

        if dry_run:
            return f"[DRY RUN] Would execute: {command}"

        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=params.get("timeout", 60),
                cwd=working_dir,
            )
            output = result.stdout.strip()
            if result.stderr:
                output += f"\nSTDERR: {result.stderr.strip()}"
            if result.returncode != 0:
                raise RuntimeError(
                    f"Command exited with code {result.returncode}: {output}"
                )
            return output
        except subprocess.TimeoutExpired:
            raise TimeoutError(f"Command timed out: {command}")

    def validate_params(self, params: dict[str, Any]) -> list[str]:
        errors = []
        if "command" not in params:
            errors.append("Shell action requires 'command' parameter")
        return errors
