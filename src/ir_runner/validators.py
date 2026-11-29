"""Validate playbook schema and references."""

from __future__ import annotations

from ir_runner.models import Playbook

REGISTERED_ACTIONS = {
    "shell",
    "http",
    "notify.slack",
    "notify.email",
    "notify.teams",
    "ioc.block_ip",
    "ioc.lookup_ip",
    "ioc.lookup_hash",
    "collect.capture_state",
    "collect.copy_file",
    "enrich.vt_lookup",
    "enrich.abuseipdb_lookup",
    "enrich.urlhaus_lookup",
}


def validate_playbook(playbook: Playbook) -> list[str]:
    """Validate a loaded playbook and return a list of error messages."""
    errors: list[str] = []

    if not playbook.name:
        errors.append("Playbook name is empty")

    if not playbook.steps:
        errors.append("Playbook has no steps")
        return errors

    step_ids = set()
    for step in playbook.steps:
        if step.id in step_ids:
            errors.append(f"Duplicate step ID: {step.id}")
        step_ids.add(step.id)

        if not step.name:
            errors.append(f"Step '{step.id}' has an empty name")

        if step.action not in REGISTERED_ACTIONS:
            errors.append(
                f"Step '{step.id}' uses unregistered action: {step.action}"
            )

        if step.on_success and step.on_success not in {s.id for s in playbook.steps}:
            errors.append(
                f"Step '{step.id}' on_success references unknown step: {step.on_success}"
            )

        if step.on_failure and step.on_failure not in {s.id for s in playbook.steps}:
            errors.append(
                f"Step '{step.id}' on_failure references unknown step: {step.on_failure}"
            )

        if step.timeout <= 0:
            errors.append(f"Step '{step.id}' has invalid timeout: {step.timeout}")

    return errors
