"""Tests for HTML report generator."""

from datetime import datetime, timedelta
from pathlib import Path

from ir_runner.models import RunResult, StepResult
from ir_runner.reporter import generate_html_report, write_report


def _make_run_result(status="completed", steps=None):
    now = datetime.utcnow()
    if steps is None:
        steps = [
            StepResult(step_id="s1", step_name="Step One", action="shell", status="success", output="ok", duration_ms=100),
            StepResult(step_id="s2", step_name="Step Two", action="http", status="failed", error="timeout", duration_ms=500),
            StepResult(step_id="s3", step_name="Step Three", action="shell", status="skipped", output="condition not met"),
        ]
    return RunResult(
        playbook_name="Test Playbook",
        run_id="abc12345",
        started_at=now,
        completed_at=now + timedelta(seconds=1),
        status=status,
        step_results=steps,
        variables={"host": "pc1", "api_key": "secret123"},
    )


class TestReporter:
    def test_html_contains_playbook_name(self):
        rr = _make_run_result()
        html = generate_html_report(rr)
        assert "Test Playbook" in html

    def test_html_contains_run_id(self):
        rr = _make_run_result()
        html = generate_html_report(rr)
        assert "abc12345" in html

    def test_html_contains_step_names(self):
        rr = _make_run_result()
        html = generate_html_report(rr)
        assert "Step One" in html
        assert "Step Two" in html
        assert "Step Three" in html

    def test_html_contains_status_badges(self):
        rr = _make_run_result()
        html = generate_html_report(rr)
        assert "SUCCESS" in html
        assert "FAILED" in html
        assert "SKIPPED" in html

    def test_html_redacts_secrets(self):
        rr = _make_run_result()
        html = generate_html_report(rr)
        assert "secret123" not in html
        assert "REDACTED" in html

    def test_html_shows_non_secret_vars(self):
        rr = _make_run_result()
        html = generate_html_report(rr)
        assert "pc1" in html

    def test_html_shows_error(self):
        rr = _make_run_result()
        html = generate_html_report(rr)
        assert "timeout" in html

    def test_html_escapes_xss(self):
        steps = [
            StepResult(
                step_id="s1",
                step_name="<script>alert(1)</script>",
                action="shell",
                status="success",
                output="<img src=x>",
            ),
        ]
        rr = _make_run_result(steps=steps)
        html = generate_html_report(rr)
        assert "<script>" not in html
        assert "&lt;script&gt;" in html

    def test_html_valid_structure(self):
        rr = _make_run_result()
        html = generate_html_report(rr)
        assert html.startswith("<!DOCTYPE html>")
        assert "</html>" in html
        assert "<table>" in html

    def test_write_report(self, tmp_path):
        rr = _make_run_result()
        path = write_report(rr, tmp_path)
        assert path.exists()
        assert path.name.startswith("run-")
        assert path.suffix == ".html"
        content = path.read_text()
        assert "Test Playbook" in content

    def test_write_report_creates_dir(self, tmp_path):
        output_dir = tmp_path / "sub" / "dir"
        rr = _make_run_result()
        path = write_report(rr, output_dir)
        assert path.exists()

    def test_dry_run_badge(self):
        steps = [
            StepResult(step_id="s1", step_name="Dry", action="shell", status="dry_run", output="[DRY RUN] echo"),
        ]
        rr = _make_run_result(steps=steps)
        html = generate_html_report(rr)
        assert "DRY_RUN" in html

    def test_empty_run(self):
        rr = _make_run_result(steps=[])
        html = generate_html_report(rr)
        assert "Test Playbook" in html
        assert "<tbody>" in html
