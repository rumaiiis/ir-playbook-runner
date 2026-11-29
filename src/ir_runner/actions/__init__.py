"""Action handlers for playbook steps."""

from __future__ import annotations

from ir_runner.actions.base import Action
from ir_runner.actions.shell import ShellAction
from ir_runner.actions.http import HttpAction
from ir_runner.actions.notify import SlackNotifyAction, EmailNotifyAction, TeamsNotifyAction
from ir_runner.actions.ioc import BlockIpAction, LookupIpAction, LookupHashAction
from ir_runner.actions.collect import CaptureStateAction, CopyFileAction
from ir_runner.actions.enrich import VtLookupAction, AbuseipdbLookupAction, UrlhausLookupAction

ACTION_REGISTRY: dict[str, type[Action]] = {
    "shell": ShellAction,
    "http": HttpAction,
    "notify.slack": SlackNotifyAction,
    "notify.email": EmailNotifyAction,
    "notify.teams": TeamsNotifyAction,
    "ioc.block_ip": BlockIpAction,
    "ioc.lookup_ip": LookupIpAction,
    "ioc.lookup_hash": LookupHashAction,
    "collect.capture_state": CaptureStateAction,
    "collect.copy_file": CopyFileAction,
    "enrich.vt_lookup": VtLookupAction,
    "enrich.abuseipdb_lookup": AbuseipdbLookupAction,
    "enrich.urlhaus_lookup": UrlhausLookupAction,
}


def get_action(action_name: str) -> Action:
    """Get an action handler by name."""
    action_cls = ACTION_REGISTRY.get(action_name)
    if action_cls is None:
        raise ValueError(f"Unknown action: {action_name}")
    return action_cls()
