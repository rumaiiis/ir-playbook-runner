"""Tests for action handlers."""

import sys

import pytest

from ir_runner.actions import get_action, ACTION_REGISTRY
from ir_runner.actions.base import Action
from ir_runner.actions.shell import ShellAction
from ir_runner.actions.http import HttpAction
from ir_runner.actions.notify import SlackNotifyAction, EmailNotifyAction, TeamsNotifyAction
from ir_runner.actions.ioc import BlockIpAction, LookupIpAction, LookupHashAction
from ir_runner.actions.enrich import VtLookupAction, AbuseipdbLookupAction, UrlhausLookupAction
from ir_runner.actions.collect import CaptureStateAction, CopyFileAction
from ir_runner.context import ExecutionContext


@pytest.fixture
def ctx():
    return ExecutionContext()


class TestActionRegistry:
    def test_get_known_action(self):
        action = get_action("shell")
        assert isinstance(action, ShellAction)

    def test_get_unknown_action(self):
        with pytest.raises(ValueError, match="Unknown action"):
            get_action("nonexistent")

    def test_all_registered_actions_instantiate(self):
        for name, cls in ACTION_REGISTRY.items():
            action = cls()
            assert isinstance(action, Action)
            assert action.name == name


class TestShellAction:
    def test_dry_run(self, ctx):
        action = ShellAction()
        result = action.execute({"command": "echo hello"}, ctx, dry_run=True)
        assert "[DRY RUN]" in result
        assert "echo hello" in result

    def test_live_run(self, ctx):
        action = ShellAction()
        result = action.execute({"command": "echo hello"}, ctx, dry_run=False)
        assert "hello" in result

    def test_nonzero_exit(self, ctx):
        action = ShellAction()
        with pytest.raises(RuntimeError, match="exited with code 42"):
            action.execute({"command": "exit 42"}, ctx, dry_run=False)

    def test_stderr(self, ctx):
        action = ShellAction()
        result = action.execute({"command": "echo err >&2"}, ctx, dry_run=False)
        assert "STDERR" in result

    def test_timeout(self, ctx):
        action = ShellAction()
        with pytest.raises(TimeoutError):
            # Cross-platform sleep: "sleep" is not a command on Windows.
            command = f'"{sys.executable}" -c "import time; time.sleep(5)"'
            action.execute({"command": command, "timeout": 1}, ctx, dry_run=False)

    def test_validate_missing_command(self):
        action = ShellAction()
        errors = action.validate_params({})
        assert len(errors) == 1


class TestHttpAction:
    def test_dry_run(self, ctx):
        action = HttpAction()
        result = action.execute(
            {"url": "http://example.test", "method": "POST", "body": {"key": "val"}},
            ctx,
            dry_run=True,
        )
        assert "[DRY RUN]" in result
        assert "POST" in result
        assert "example.test" in result

    def test_dry_run_redacts_auth(self, ctx):
        action = HttpAction()
        result = action.execute(
            {
                "url": "http://example.test",
                "headers": {"Authorization": "Bearer secret123"},
            },
            ctx,
            dry_run=True,
        )
        assert "secret123" not in result
        assert "***" in result

    def test_validate_missing_url(self):
        action = HttpAction()
        errors = action.validate_params({})
        assert any("url" in e for e in errors)

    def test_validate_bad_method(self):
        action = HttpAction()
        errors = action.validate_params({"url": "http://test", "method": "INVALID"})
        assert any("method" in e.lower() for e in errors)


class TestNotifyActions:
    def test_slack_dry_run(self, ctx):
        action = SlackNotifyAction()
        result = action.execute(
            {"webhook_url": "http://hooks.test", "message": "test alert", "channel": "#soc"},
            ctx,
            dry_run=True,
        )
        assert "[DRY RUN]" in result
        assert "#soc" in result

    def test_slack_validate(self):
        action = SlackNotifyAction()
        errors = action.validate_params({})
        assert len(errors) == 2

    def test_email_dry_run(self, ctx):
        action = EmailNotifyAction()
        result = action.execute(
            {
                "smtp_host": "mail.test",
                "from_addr": "soc@test",
                "to_addrs": ["admin@test"],
                "subject": "Alert",
                "body": "Incident detected",
            },
            ctx,
            dry_run=True,
        )
        assert "[DRY RUN]" in result
        assert "mail.test" in result
        assert "admin@test" in result

    def test_email_string_to_addrs(self, ctx):
        action = EmailNotifyAction()
        result = action.execute(
            {
                "from_addr": "soc@test",
                "to_addrs": "single@test",
                "subject": "Alert",
            },
            ctx,
            dry_run=True,
        )
        assert "single@test" in result

    def test_email_validate(self):
        action = EmailNotifyAction()
        errors = action.validate_params({})
        assert len(errors) == 3

    def test_teams_dry_run(self, ctx):
        action = TeamsNotifyAction()
        result = action.execute(
            {"webhook_url": "http://teams.test", "message": "alert"},
            ctx,
            dry_run=True,
        )
        assert "[DRY RUN]" in result

    def test_teams_validate(self):
        action = TeamsNotifyAction()
        errors = action.validate_params({})
        assert len(errors) == 2


class TestIocActions:
    def test_block_ip_dry_run(self, ctx):
        action = BlockIpAction()
        result = action.execute(
            {"ip": "198.51.100.1", "firewall_api": "http://fw.test"},
            ctx,
            dry_run=True,
        )
        assert "[DRY RUN]" in result
        assert "198.51.100.1" in result

    def test_block_ip_validate(self):
        action = BlockIpAction()
        errors = action.validate_params({})
        assert len(errors) == 2

    def test_lookup_ip_dry_run(self, ctx):
        action = LookupIpAction()
        result = action.execute({"ip": "198.51.100.1"}, ctx, dry_run=True)
        assert "[DRY RUN]" in result

    def test_lookup_ip_no_key(self, ctx, monkeypatch):
        monkeypatch.delenv("ABUSEIPDB_API_KEY", raising=False)
        action = LookupIpAction()
        result = action.execute({"ip": "198.51.100.1"}, ctx, dry_run=False)
        assert "skipped" in result.lower()

    def test_lookup_hash_dry_run(self, ctx):
        action = LookupHashAction()
        result = action.execute({"hash": "abc123"}, ctx, dry_run=True)
        assert "[DRY RUN]" in result

    def test_lookup_hash_no_key(self, ctx, monkeypatch):
        monkeypatch.delenv("VT_API_KEY", raising=False)
        action = LookupHashAction()
        result = action.execute({"hash": "abc123"}, ctx, dry_run=False)
        assert "skipped" in result.lower()


class TestEnrichActions:
    def test_vt_dry_run(self, ctx):
        action = VtLookupAction()
        result = action.execute({"indicator": "evil.test"}, ctx, dry_run=True)
        assert "[DRY RUN]" in result

    def test_vt_no_key(self, ctx, monkeypatch):
        monkeypatch.delenv("VT_API_KEY", raising=False)
        action = VtLookupAction()
        result = action.execute({"indicator": "evil.test"}, ctx, dry_run=False)
        assert "skipped" in result.lower()

    def test_abuseipdb_dry_run(self, ctx):
        action = AbuseipdbLookupAction()
        result = action.execute({"ip": "198.51.100.1"}, ctx, dry_run=True)
        assert "[DRY RUN]" in result

    def test_abuseipdb_no_key(self, ctx, monkeypatch):
        monkeypatch.delenv("ABUSEIPDB_API_KEY", raising=False)
        action = AbuseipdbLookupAction()
        result = action.execute({"ip": "198.51.100.1"}, ctx, dry_run=False)
        assert "skipped" in result.lower()

    def test_urlhaus_dry_run(self, ctx):
        action = UrlhausLookupAction()
        result = action.execute({"url": "http://evil.test/payload"}, ctx, dry_run=True)
        assert "[DRY RUN]" in result


class TestCollectActions:
    def test_capture_state_dry_run(self, ctx):
        action = CaptureStateAction()
        result = action.execute(
            {"commands": ["whoami", "hostname"]}, ctx, dry_run=True
        )
        assert "[DRY RUN]" in result
        assert "whoami" in result

    def test_capture_state_live(self, ctx):
        action = CaptureStateAction()
        result = action.execute(
            {"commands": ["echo captured"]}, ctx, dry_run=False
        )
        assert "captured" in result

    def test_capture_state_string_command(self, ctx):
        action = CaptureStateAction()
        result = action.execute(
            {"commands": "echo single"}, ctx, dry_run=True
        )
        assert "single" in result

    def test_capture_state_validate(self):
        action = CaptureStateAction()
        errors = action.validate_params({})
        assert len(errors) == 1

    def test_copy_file_dry_run(self, ctx):
        action = CopyFileAction()
        result = action.execute(
            {"src": "/tmp/evidence.log", "dest": "/tmp/backup/"},
            ctx,
            dry_run=True,
        )
        assert "[DRY RUN]" in result
        assert "evidence.log" in result

    def test_copy_file_live(self, ctx, tmp_path):
        src = tmp_path / "source.txt"
        src.write_text("evidence data")
        dest = tmp_path / "copy.txt"

        action = CopyFileAction()
        result = action.execute(
            {"src": str(src), "dest": str(dest)}, ctx, dry_run=False
        )
        assert "Copied" in result
        assert dest.read_text() == "evidence data"

    def test_copy_file_missing_src(self, ctx, tmp_path):
        action = CopyFileAction()
        with pytest.raises(RuntimeError):
            action.execute(
                {"src": str(tmp_path / "nope"), "dest": str(tmp_path / "x")},
                ctx,
                dry_run=False,
            )

    def test_copy_file_validate(self):
        action = CopyFileAction()
        errors = action.validate_params({})
        assert len(errors) == 2
