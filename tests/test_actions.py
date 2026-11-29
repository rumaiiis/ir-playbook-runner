"""Tests for action handlers."""

from __future__ import annotations

from unittest.mock import patch, MagicMock

import pytest

from ir_runner.actions import get_action, ACTION_REGISTRY
from ir_runner.actions.shell import ShellAction
from ir_runner.actions.http import HttpAction
from ir_runner.actions.notify import SlackNotifyAction, EmailNotifyAction, TeamsNotifyAction
from ir_runner.actions.ioc import BlockIpAction, LookupIpAction, LookupHashAction
from ir_runner.actions.collect import CaptureStateAction, CopyFileAction
from ir_runner.actions.enrich import VtLookupAction, AbuseipdbLookupAction, UrlhausLookupAction
from ir_runner.context import ExecutionContext


@pytest.fixture
def ctx() -> ExecutionContext:
    return ExecutionContext()


class TestGetAction:
    def test_all_registered(self):
        for name in ACTION_REGISTRY:
            action = get_action(name)
            assert action is not None

    def test_unknown_action(self):
        with pytest.raises(ValueError, match="Unknown action"):
            get_action("nonexistent")


class TestShellAction:
    def test_execute(self, ctx):
        action = ShellAction()
        output = action.execute({"command": "echo hello"}, ctx)
        assert "hello" in output

    def test_dry_run(self, ctx):
        action = ShellAction()
        output = action.execute({"command": "echo hello"}, ctx, dry_run=True)
        assert "DRY RUN" in output
        assert "echo hello" in output

    def test_nonzero_exit(self, ctx):
        action = ShellAction()
        with pytest.raises(RuntimeError, match="exited with code 42"):
            action.execute({"command": "exit 42"}, ctx)

    def test_stderr_captured(self, ctx):
        action = ShellAction()
        output = action.execute({"command": "echo err >&2"}, ctx)
        assert "STDERR" in output

    def test_validate_missing_command(self):
        action = ShellAction()
        errors = action.validate_params({})
        assert len(errors) == 1


class TestHttpAction:
    def test_dry_run(self, ctx):
        action = HttpAction()
        output = action.execute(
            {"url": "http://example.com", "method": "POST", "body": {"key": "val"}},
            ctx, dry_run=True,
        )
        assert "DRY RUN" in output
        assert "POST" in output

    def test_dry_run_redacts_auth(self, ctx):
        action = HttpAction()
        output = action.execute(
            {"url": "http://x", "headers": {"Authorization": "Bearer secret123"}},
            ctx, dry_run=True,
        )
        assert "secret123" not in output
        assert "***" in output

    def test_validate_missing_url(self):
        action = HttpAction()
        errors = action.validate_params({})
        assert any("url" in e for e in errors)

    def test_validate_bad_method(self):
        action = HttpAction()
        errors = action.validate_params({"url": "http://x", "method": "YEET"})
        assert any("method" in e.lower() for e in errors)


class TestSlackNotifyAction:
    def test_dry_run(self, ctx):
        action = SlackNotifyAction()
        output = action.execute(
            {"webhook_url": "https://hooks.slack.com/x", "message": "Alert!"},
            ctx, dry_run=True,
        )
        assert "DRY RUN" in output
        assert "Alert!" in output

    def test_dry_run_with_channel(self, ctx):
        action = SlackNotifyAction()
        output = action.execute(
            {"webhook_url": "https://hooks.slack.com/x", "message": "Hi", "channel": "#soc"},
            ctx, dry_run=True,
        )
        assert "#soc" in output

    def test_validate_missing_params(self):
        action = SlackNotifyAction()
        errors = action.validate_params({})
        assert len(errors) == 2


class TestEmailNotifyAction:
    def test_dry_run(self, ctx):
        action = EmailNotifyAction()
        output = action.execute(
            {
                "smtp_host": "mail.test",
                "from_addr": "noreply@test.com",
                "to_addrs": ["admin@test.com"],
                "subject": "Alert",
                "body": "Incident detected",
            },
            ctx, dry_run=True,
        )
        assert "DRY RUN" in output
        assert "admin@test.com" in output

    def test_validate(self):
        action = EmailNotifyAction()
        errors = action.validate_params({})
        assert len(errors) == 3


class TestTeamsNotifyAction:
    def test_dry_run(self, ctx):
        action = TeamsNotifyAction()
        output = action.execute(
            {"webhook_url": "https://teams.webhook/x", "message": "Alert!"},
            ctx, dry_run=True,
        )
        assert "DRY RUN" in output

    def test_validate(self):
        action = TeamsNotifyAction()
        errors = action.validate_params({})
        assert len(errors) == 2


class TestBlockIpAction:
    def test_dry_run(self, ctx):
        action = BlockIpAction()
        output = action.execute(
            {"ip": "198.51.100.1", "firewall_api": "https://fw/api", "api_key": "k"},
            ctx, dry_run=True,
        )
        assert "DRY RUN" in output
        assert "198.51.100.1" in output

    def test_validate(self):
        action = BlockIpAction()
        errors = action.validate_params({})
        assert len(errors) == 2


class TestLookupIpAction:
    def test_dry_run(self, ctx):
        action = LookupIpAction()
        output = action.execute({"ip": "1.2.3.4"}, ctx, dry_run=True)
        assert "DRY RUN" in output
        assert "1.2.3.4" in output

    def test_no_api_key(self, ctx, monkeypatch):
        monkeypatch.delenv("ABUSEIPDB_API_KEY", raising=False)
        action = LookupIpAction()
        output = action.execute({"ip": "1.2.3.4"}, ctx)
        assert "skipped" in output.lower()


class TestLookupHashAction:
    def test_dry_run(self, ctx):
        action = LookupHashAction()
        output = action.execute({"hash": "abc123"}, ctx, dry_run=True)
        assert "DRY RUN" in output

    def test_no_api_key(self, ctx, monkeypatch):
        monkeypatch.delenv("VT_API_KEY", raising=False)
        action = LookupHashAction()
        output = action.execute({"hash": "abc123"}, ctx)
        assert "skipped" in output.lower()


class TestCaptureStateAction:
    def test_dry_run(self, ctx):
        action = CaptureStateAction()
        output = action.execute({"commands": ["whoami", "date"]}, ctx, dry_run=True)
        assert "DRY RUN" in output
        assert "whoami" in output

    def test_execute(self, ctx):
        action = CaptureStateAction()
        output = action.execute({"commands": ["echo captured"]}, ctx)
        assert "captured" in output

    def test_string_commands(self, ctx):
        action = CaptureStateAction()
        output = action.execute({"commands": "echo single"}, ctx)
        assert "single" in output

    def test_validate(self):
        action = CaptureStateAction()
        errors = action.validate_params({})
        assert len(errors) == 1


class TestCopyFileAction:
    def test_dry_run(self, ctx):
        action = CopyFileAction()
        output = action.execute({"src": "/a", "dest": "/b"}, ctx, dry_run=True)
        assert "DRY RUN" in output

    def test_validate(self):
        action = CopyFileAction()
        errors = action.validate_params({})
        assert len(errors) == 2


class TestVtLookupAction:
    def test_dry_run(self, ctx):
        action = VtLookupAction()
        output = action.execute({"indicator": "badfile.exe"}, ctx, dry_run=True)
        assert "DRY RUN" in output

    def test_no_api_key(self, ctx, monkeypatch):
        monkeypatch.delenv("VT_API_KEY", raising=False)
        action = VtLookupAction()
        output = action.execute({"indicator": "x"}, ctx)
        assert "skipped" in output.lower()


class TestAbuseipdbLookupAction:
    def test_dry_run(self, ctx):
        action = AbuseipdbLookupAction()
        output = action.execute({"ip": "1.2.3.4"}, ctx, dry_run=True)
        assert "DRY RUN" in output

    def test_no_api_key(self, ctx, monkeypatch):
        monkeypatch.delenv("ABUSEIPDB_API_KEY", raising=False)
        action = AbuseipdbLookupAction()
        output = action.execute({"ip": "1.2.3.4"}, ctx)
        assert "skipped" in output.lower()


class TestUrlhausLookupAction:
    def test_dry_run(self, ctx):
        action = UrlhausLookupAction()
        output = action.execute({"url": "http://evil.test"}, ctx, dry_run=True)
        assert "DRY RUN" in output
        assert "evil.test" in output
