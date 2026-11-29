"""Tests for playbook execution engine."""

from ir_runner.engine import PlaybookEngine
from ir_runner.models import Playbook, PlaybookStep


class TestEngine:
    def test_simple_run(self, simple_playbook):
        engine = PlaybookEngine(dry_run=True)
        result = engine.run(simple_playbook)
        assert result.status == "completed"
        assert len(result.step_results) == 2
        assert all(sr.status == "dry_run" for sr in result.step_results)

    def test_live_run(self, simple_playbook):
        engine = PlaybookEngine(dry_run=False)
        result = engine.run(simple_playbook)
        assert result.status == "completed"
        assert result.step_results[0].status == "success"
        assert "hello" in result.step_results[0].output

    def test_variables_passed(self, simple_playbook):
        engine = PlaybookEngine(dry_run=True)
        result = engine.run(simple_playbook, variables={"extra": "val"})
        assert result.variables.get("extra") == "val"
        assert result.variables.get("test_var") == "test_value"

    def test_branching(self, branching_playbook):
        engine = PlaybookEngine(dry_run=False)
        result = engine.run(branching_playbook)
        assert result.status == "completed"
        step_ids = [sr.step_id for sr in result.step_results]
        assert "start" in step_ids
        assert "end" in step_ids
        assert "middle" not in step_ids

    def test_condition_met(self, conditional_playbook):
        engine = PlaybookEngine(dry_run=False)
        result = engine.run(
            conditional_playbook,
            alert={"severity": "critical"},
        )
        assert result.status == "completed"
        assert len(result.step_results) == 2
        assert result.step_results[1].status == "success"

    def test_condition_not_met(self, conditional_playbook):
        engine = PlaybookEngine(dry_run=False)
        result = engine.run(
            conditional_playbook,
            alert={"severity": "low"},
        )
        assert result.status == "completed"
        assert len(result.step_results) == 2
        assert result.step_results[1].status == "skipped"

    def test_continue_on_error(self, error_playbook):
        engine = PlaybookEngine(dry_run=False)
        result = engine.run(error_playbook)
        assert result.status == "completed"
        assert len(result.step_results) == 3
        assert result.step_results[0].status == "success"
        assert result.step_results[2].status == "success"

    def test_stop_on_error(self):
        pb = Playbook(
            id="stop",
            name="Stop on Error",
            description="",
            steps=[
                PlaybookStep(
                    id="fail",
                    name="Fail",
                    action="shell",
                    params={"command": "exit 1"},
                    continue_on_error=False,
                ),
                PlaybookStep(
                    id="after",
                    name="After",
                    action="shell",
                    params={"command": "echo should not run"},
                ),
            ],
        )
        engine = PlaybookEngine(dry_run=False)
        result = engine.run(pb)
        assert result.status == "failed"
        assert len(result.step_results) == 1

    def test_on_failure_branching(self):
        pb = Playbook(
            id="onfail",
            name="On Failure",
            description="",
            steps=[
                PlaybookStep(
                    id="fail",
                    name="Will fail",
                    action="shell",
                    params={"command": "exit 1"},
                    on_failure="recover",
                ),
                PlaybookStep(
                    id="skip",
                    name="Skipped by branch",
                    action="shell",
                    params={"command": "echo skip"},
                ),
                PlaybookStep(
                    id="recover",
                    name="Recovery",
                    action="shell",
                    params={"command": "echo recovered"},
                ),
            ],
        )
        engine = PlaybookEngine(dry_run=False)
        result = engine.run(pb)
        step_ids = [sr.step_id for sr in result.step_results]
        assert "fail" in step_ids
        assert "recover" in step_ids
        assert "skip" not in step_ids

    def test_dry_run_no_side_effects(self):
        pb = Playbook(
            id="dry",
            name="Dry",
            description="",
            steps=[
                PlaybookStep(
                    id="s1",
                    name="Echo",
                    action="shell",
                    params={"command": "echo test"},
                ),
            ],
        )
        engine = PlaybookEngine(dry_run=True)
        result = engine.run(pb)
        assert result.step_results[0].status == "dry_run"
        assert "[DRY RUN]" in result.step_results[0].output

    def test_run_id_generated(self, simple_playbook):
        engine = PlaybookEngine(dry_run=True)
        result = engine.run(simple_playbook)
        assert len(result.run_id) == 8

    def test_alert_context(self):
        pb = Playbook(
            id="alert",
            name="Alert",
            description="",
            steps=[
                PlaybookStep(
                    id="s1",
                    name="Check",
                    action="shell",
                    params={"command": "echo {{ alert.source_ip }}"},
                ),
            ],
        )
        engine = PlaybookEngine(dry_run=True)
        result = engine.run(pb, alert={"source_ip": "198.51.100.1"})
        assert "198.51.100.1" in result.step_results[0].output

    def test_step_output_chaining(self):
        pb = Playbook(
            id="chain",
            name="Chain",
            description="",
            steps=[
                PlaybookStep(
                    id="s1",
                    name="Produce",
                    action="shell",
                    params={"command": "echo chain_value"},
                ),
                PlaybookStep(
                    id="s2",
                    name="Consume",
                    action="shell",
                    params={"command": "echo got {{ steps.s1.output }}"},
                ),
            ],
        )
        engine = PlaybookEngine(dry_run=False)
        result = engine.run(pb)
        assert "chain_value" in result.step_results[1].output

    def test_verbose_mode(self, simple_playbook):
        engine = PlaybookEngine(dry_run=True, verbose=True)
        result = engine.run(simple_playbook)
        assert result.status == "completed"
