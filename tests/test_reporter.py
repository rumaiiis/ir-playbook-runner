"""Tests for HTML report generation."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from ir_runner.models import RunResult, StepResult
from ir_runner.reporter import generate_html_report, write_report, _render_var_row, _esc


@pytest.fixture
def sample_result() -> RunResult:
    now = datetime.utcnow()
    return RunResult(
        playbook_name="Test Playbook",
        run_id="abc12345",
        started_at=now,
        completed_at=now,
        status="completed",
        step_results=[
            StepResult(
                step_id="s1", step_name="Good Step", action="shell",
                status="success", output="all good", started_at=now, duration_ms=10,
            ),
            StepResult(
                step_id="s2", step_name="Bad Step", action="http",
                status="failed", output="", error="Connection refused",
                started_at=now, duration_ms=50,
            ),
            StepResult(
                step_id="s3", step_name="Skipped Step", action="shell",
                status="skipped", output="Condition not met", started_at=now, duration_ms=0,
            ),
        ],
        variables={"host": "ws-001", "api_key": "secret123"},
    )


class TestGenerateReport:
    def test_contains_playbook_name(self, sample_result):
        html = generate_html_report(sample_result)
        assert "Test Playbook" in html

    def test_contains_run_id(self, sample_result):
        html = generate_html_report(sample_result)
        assert "abc12345" in html

    def test_contains_step_names(self, sample_result):
        html = generate_html_report(sample_result)
        assert "Good Step" in html
        assert "Bad Step" in html
        assert "Skipped Step" in html

    def test_contains_error(self, sample_result):
        html = generate_html_report(sample_result)
        assert "Connection refused" in html

    def test_contains_status_badges(self, sample_result):
        html = generate_html_report(sample_result)
        assert "badge-success" in html
        assert "badge-failed" in html
        assert "badge-skipped" in html

    def test_valid_html_structure(self, sample_result):
        html = generate_html_report(sample_result)
        assert html.startswith("<!DOCTYPE html>")
        assert "</html>" in html
        assert "<table>" in html

    def test_dark_theme_colors(self, sample_result):
        html = generate_html_report(sample_result)
        assert "#0d1117" in html
        assert "#161b22" in html


class TestVarRedaction:
    def test_redacts_api_key(self):
        row = _render_var_row("api_key", "supersecret")
        assert "supersecret" not in row
        assert "REDACTED" in row

    def test_redacts_token(self):
        row = _render_var_row("auth_token", "tok123")
        assert "tok123" not in row

    def test_redacts_password(self):
        row = _render_var_row("db_password", "pass123")
        assert "pass123" not in row

    def test_redacts_secret(self):
        row = _render_var_row("my_secret", "value")
        assert "value" not in row

    def test_no_redaction_normal_var(self):
        row = _render_var_row("hostname", "ws-001")
        assert "ws-001" in row


class TestWriteReport:
    def test_writes_file(self, sample_result, tmp_path: Path):
        path = write_report(sample_result, tmp_path)
        assert path.exists()
        assert path.name == f"run-{sample_result.run_id}.html"
        content = path.read_text()
        assert "Test Playbook" in content

    def test_creates_directory(self, sample_result, tmp_path: Path):
        out_dir = tmp_path / "sub" / "dir"
        path = write_report(sample_result, out_dir)
        assert path.exists()


class TestEscape:
    def test_html_escape(self):
        assert _esc("<script>") == "&lt;script&gt;"
        assert _esc('a "b" c') == "a &quot;b&quot; c"
        assert _esc("x & y") == "x &amp; y"
