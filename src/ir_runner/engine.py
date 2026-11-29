"""Playbook execution engine."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime
from typing import Any

from ir_runner.actions import get_action
from ir_runner.conditions import evaluate_condition
from ir_runner.context import ExecutionContext
from ir_runner.models import Playbook, RunResult, StepResult

logger = logging.getLogger(__name__)


class PlaybookEngine:
    """Execute playbook steps with branching, conditions, and dry-run support."""

    def __init__(self, dry_run: bool = False, verbose: bool = False) -> None:
        self.dry_run = dry_run
        self.verbose = verbose

    def run(
        self,
        playbook: Playbook,
        variables: dict[str, Any] | None = None,
        alert: dict[str, Any] | None = None,
    ) -> RunResult:
        """Execute a playbook and return the run result."""
        run_id = str(uuid.uuid4())[:8]
        started_at = datetime.utcnow()

        context = ExecutionContext(
            variables={**playbook.variables, **(variables or {})},
            alert=alert or {},
        )

        step_results: list[StepResult] = []
        status = "completed"

        step_map = {step.id: step for step in playbook.steps}
        step_index = 0

        while step_index < len(playbook.steps):
            step = playbook.steps[step_index]
            step_start = datetime.utcnow()

            if step.condition:
                resolved_condition = context.resolve(step.condition)
                if not evaluate_condition(resolved_condition, context):
                    result = StepResult(
                        step_id=step.id,
                        step_name=step.name,
                        action=step.action,
                        status="skipped",
                        output=f"Condition not met: {step.condition}",
                        started_at=step_start,
                        duration_ms=0,
                    )
                    step_results.append(result)
                    self._log_step(result)
                    step_index += 1
                    continue

            resolved_params = context.resolve(step.params)

            try:
                action = get_action(step.action)
                output = action.execute(resolved_params, context, dry_run=self.dry_run)

                duration = int((datetime.utcnow() - step_start).total_seconds() * 1000)
                step_status = "dry_run" if self.dry_run else "success"

                result = StepResult(
                    step_id=step.id,
                    step_name=step.name,
                    action=step.action,
                    status=step_status,
                    output=output,
                    started_at=step_start,
                    duration_ms=duration,
                )
                step_results.append(result)
                self._log_step(result)

                context.set_step_output(step.id, output)

                if step.on_success and step.on_success in step_map:
                    target_ids = [s.id for s in playbook.steps]
                    if step.on_success in target_ids:
                        step_index = target_ids.index(step.on_success)
                        continue

            except Exception as exc:
                duration = int((datetime.utcnow() - step_start).total_seconds() * 1000)
                result = StepResult(
                    step_id=step.id,
                    step_name=step.name,
                    action=step.action,
                    status="failed",
                    output="",
                    error=str(exc),
                    started_at=step_start,
                    duration_ms=duration,
                )
                step_results.append(result)
                self._log_step(result)

                if step.on_failure and step.on_failure in step_map:
                    target_ids = [s.id for s in playbook.steps]
                    if step.on_failure in target_ids:
                        step_index = target_ids.index(step.on_failure)
                        continue

                if not step.continue_on_error:
                    status = "failed"
                    break

            step_index += 1

        completed_at = datetime.utcnow()

        return RunResult(
            playbook_name=playbook.name,
            run_id=run_id,
            started_at=started_at,
            completed_at=completed_at,
            status=status,
            step_results=step_results,
            variables=context._variables,
        )

    def _log_step(self, result: StepResult) -> None:
        """Log step execution."""
        icon = {
            "success": "[OK]",
            "failed": "[FAIL]",
            "skipped": "[SKIP]",
            "dry_run": "[DRY]",
        }.get(result.status, "[??]")

        msg = f"  {icon} {result.step_name} ({result.action}) -- {result.duration_ms}ms"
        if result.error:
            msg += f" -- ERROR: {result.error}"
        if self.verbose and result.output:
            msg += f"\n      Output: {result.output[:200]}"

        logger.info(msg)
