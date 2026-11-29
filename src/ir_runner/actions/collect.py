"""Artifact collection actions."""

from __future__ import annotations

import shutil
import subprocess
from typing import Any

from ir_runner.actions.base import Action
from ir_runner.context import ExecutionContext


class CaptureStateAction(Action):
    """Capture system state by running a list of commands."""

    @property
    def name(self) -> str:
        return "collect.capture_state"

    def execute(
        self,
        params: dict[str, Any],
        context: ExecutionContext,
        dry_run: bool = False,
    ) -> str:
        commands = params.get("commands", [])
        if isinstance(commands, str):
            commands = [commands]

        if dry_run:
            cmd_list = "\n  ".join(commands)
            return f"[DRY RUN] Would capture state with commands:\n  {cmd_list}"

        outputs = []
        for cmd in commands:
            try:
                result = subprocess.run(
                    cmd, shell=True, capture_output=True, text=True, timeout=30,
                )
                outputs.append(f"$ {cmd}\n{result.stdout.strip()}")
            except subprocess.TimeoutExpired:
                outputs.append(f"$ {cmd}\n[TIMEOUT]")
            except Exception as exc:
                outputs.append(f"$ {cmd}\n[ERROR: {exc}]")

        return "\n---\n".join(outputs)

    def validate_params(self, params: dict[str, Any]) -> list[str]:
        errors = []
        if "commands" not in params:
            errors.append("capture_state requires 'commands' parameter")
        return errors


class CopyFileAction(Action):
    """Copy a file for evidence preservation."""

    @property
    def name(self) -> str:
        return "collect.copy_file"

    def execute(
        self,
        params: dict[str, Any],
        context: ExecutionContext,
        dry_run: bool = False,
    ) -> str:
        src = str(params.get("src", ""))
        dest = str(params.get("dest", ""))

        if dry_run:
            return f"[DRY RUN] Would copy {src} -> {dest}"

        try:
            shutil.copy2(src, dest)
            return f"Copied {src} -> {dest}"
        except Exception as exc:
            raise RuntimeError(f"Failed to copy {src}: {exc}")

    def validate_params(self, params: dict[str, Any]) -> list[str]:
        errors = []
        if "src" not in params:
            errors.append("copy_file requires 'src' parameter")
        if "dest" not in params:
            errors.append("copy_file requires 'dest' parameter")
        return errors
