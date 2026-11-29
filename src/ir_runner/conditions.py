"""Evaluate conditional expressions for playbook branching."""

from __future__ import annotations

from ir_runner.context import ExecutionContext


def evaluate_condition(expression: str, context: ExecutionContext) -> bool:
    """Evaluate a condition expression against the execution context.

    Supported operators:
      - "X == Y"       equality
      - "X != Y"       inequality
      - "X contains Y" substring check
      - "X is set"     non-empty check
      - "X is empty"   empty check
    """
    resolved = context.resolve(expression)

    if " is set" in resolved:
        value = resolved.replace(" is set", "").strip()
        return bool(value)

    if " is empty" in resolved:
        value = resolved.replace(" is empty", "").strip()
        return not bool(value)

    if " contains " in resolved:
        parts = resolved.split(" contains ", 1)
        if len(parts) == 2:
            return parts[1].strip() in parts[0].strip()
        return False

    if " != " in resolved:
        parts = resolved.split(" != ", 1)
        if len(parts) == 2:
            return parts[0].strip() != parts[1].strip()
        return False

    if " == " in resolved:
        parts = resolved.split(" == ", 1)
        if len(parts) == 2:
            return parts[0].strip() == parts[1].strip()
        return False

    return bool(resolved.strip())
