"""Execution context with variable resolution."""

from __future__ import annotations

import os
import re
from typing import Any


class ExecutionContext:
    """Holds variables, step outputs, and resolves template expressions."""

    def __init__(
        self,
        variables: dict[str, Any] | None = None,
        alert: dict[str, Any] | None = None,
    ) -> None:
        self._variables: dict[str, Any] = dict(variables or {})
        self._alert: dict[str, Any] = dict(alert or {})
        self._step_outputs: dict[str, str] = {}

    def set_variable(self, name: str, value: Any) -> None:
        """Set a variable in the context."""
        self._variables[name] = value

    def set_step_output(self, step_id: str, output: str) -> None:
        """Store the output of a completed step."""
        self._step_outputs[step_id] = output

    def get_variable(self, name: str) -> Any:
        """Get a variable value."""
        return self._variables.get(name, "")

    def get_step_output(self, step_id: str) -> str:
        """Get the output of a completed step."""
        return self._step_outputs.get(step_id, "")

    def resolve(self, value: Any) -> Any:
        """Resolve template expressions in a value."""
        if isinstance(value, str):
            return self._resolve_string(value)
        if isinstance(value, dict):
            return {k: self.resolve(v) for k, v in value.items()}
        if isinstance(value, list):
            return [self.resolve(v) for v in value]
        return value

    def _resolve_string(self, text: str) -> str:
        """Replace {{ expr }} placeholders in a string."""
        pattern = re.compile(r"\{\{\s*(.+?)\s*\}\}")

        def _replacer(match: re.Match) -> str:
            expr = match.group(1).strip()
            return str(self._evaluate_expr(expr))

        return pattern.sub(_replacer, text)

    def _evaluate_expr(self, expr: str) -> Any:
        """Evaluate a single template expression."""
        if expr.startswith("env."):
            env_var = expr[4:]
            return os.environ.get(env_var, "")

        if expr.startswith("alert."):
            key = expr[6:]
            return self._alert.get(key, "")

        if expr.startswith("steps.") and ".output" in expr:
            parts = expr.split(".")
            if len(parts) >= 3 and parts[2] == "output":
                step_id = parts[1]
                return self._step_outputs.get(step_id, "")

        return self._variables.get(expr, "")
