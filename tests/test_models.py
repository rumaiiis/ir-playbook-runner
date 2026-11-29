"""Tests for data models."""

from datetime import datetime, timedelta

from ir_runner.models import Playbook, PlaybookStep, StepResult, RunResult


class TestPlaybookStep:
    def test_defaults(self):
        step = PlaybookStep(id="s1", name="Test", action="shell")
        assert step.params == {}
        assert step.on_success is None
        assert step.on_failure is None
        assert step.condition is None
        assert step.timeout == 60
        assert step.continue_on_error is False

    def test_custom_values(self):
        step = PlaybookStep(
            id="s1",
            name="Custom",
            action="http",
            params={"url": "http://example.test"},
            on_success="s2",
            on_failure="s3",
            condition="{{ x }} == y",
            timeout=120,
            continue_on_error=True,
        )
        assert step.action == "http"
        assert step.params["url"] == "http://example.test"
        assert step.on_success == "s2"
        assert step.timeout == 120
        assert step.continue_on_error is True


class TestPlaybook:
    def test_defaults(self):
        pb = Playbook(
            id="pb1",
            name="Test",
            description="desc",
            steps=[PlaybookStep(id="s1", name="S", action="shell")],
        )
        assert pb.version == "1.0"
        assert pb.author == ""
        assert pb.severity == "medium"
        assert pb.mitre_techniques == []
        assert pb.variables == {}
        assert pb.tags == []

    def test_full_playbook(self):
        pb = Playbook(
            id="pb1",
            name="Full",
            description="Full test",
            version="2.0",
            author="Rumais PP",
            severity="critical",
            mitre_techniques=["T1566.001"],
            variables={"host": "pc1"},
            tags=["phishing"],
            steps=[
                PlaybookStep(id="s1", name="S1", action="shell"),
                PlaybookStep(id="s2", name="S2", action="http"),
            ],
        )
        assert len(pb.steps) == 2
        assert pb.mitre_techniques == ["T1566.001"]


class TestStepResult:
    def test_creation(self):
        sr = StepResult(
            step_id="s1",
            step_name="Test",
            action="shell",
            status="success",
            output="hello",
            duration_ms=42,
        )
        assert sr.status == "success"
        assert sr.output == "hello"
        assert sr.error is None
        assert sr.duration_ms == 42

    def test_failed_result(self):
        sr = StepResult(
            step_id="s1",
            step_name="Test",
            action="shell",
            status="failed",
            error="command not found",
        )
        assert sr.status == "failed"
        assert sr.error == "command not found"


class TestRunResult:
    def test_properties(self):
        now = datetime.utcnow()
        later = now + timedelta(seconds=2)
        rr = RunResult(
            playbook_name="Test",
            run_id="abc123",
            started_at=now,
            completed_at=later,
            status="completed",
            step_results=[
                StepResult(step_id="s1", step_name="A", action="shell", status="success"),
                StepResult(step_id="s2", step_name="B", action="shell", status="failed"),
                StepResult(step_id="s3", step_name="C", action="shell", status="skipped"),
                StepResult(step_id="s4", step_name="D", action="shell", status="dry_run"),
            ],
        )
        assert rr.duration_ms == 2000
        assert rr.steps_passed == 2  # success + dry_run
        assert rr.steps_failed == 1
        assert rr.steps_skipped == 1

    def test_empty_results(self):
        now = datetime.utcnow()
        rr = RunResult(
            playbook_name="Empty",
            run_id="x",
            started_at=now,
            completed_at=now,
            status="completed",
        )
        assert rr.steps_passed == 0
        assert rr.steps_failed == 0
        assert rr.steps_skipped == 0
        assert rr.duration_ms == 0
