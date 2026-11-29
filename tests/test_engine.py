"""Tests for playbook execution engine."""

from __future__ import annotations

import pytest

from ir_runner.engine import PlaybookEngine
from ir_runner.models import Playbook, PlaybookStep


class TestBasicExecution:
    def test_run_simple(self, simple_playbook):
        engine = PlaybookEngine()
        result = engine.run(simple_playbook)
        assert result.status == "completed"
        assert len(result.step_results) == 2
        assert result.steps_passed == 2
        assert result.steps_failed == 0

    def test_dry_run(self, simple_playbook):
        engine = PlaybookEngine(dry_run=True)
        result = engine.run(simple_playbook)
        assert result.status == "completed"
        for sr in result.step_results:
            assert sr.status == "dry_run"
            assert "DRY RUN" in sr.output

    def test_run_id_generated(self, simple_playbook):
        engine = PlaybookEngine()
        result = engine.run(simple_playbook)
        assert result.run_id
        assert len(result.run_id) == 8

    def test_playbook_name_in_result(self, simple_playbook):
        engine = PlaybookEngine()
        result = engine.run(simple_playbook)
        assert result.playbook_name == "Test Playbook"


class TestVariables:
    def test_override_variables(self, simple_playbook):
        engine = PlaybookEngine(dry_run=True)
        result = engine.run(simple_playbook, variables={"extra": "val"})
        assert "extra" in result.variables
        assert result.variables["extra"] == "val"

    def test_playbook_vars_preserved(self, simple_playbook):
        engine = PlaybookEngine(dry_run=True)
        result = engine.run(simple_playbook)
        assert result.variables.get("test_var") == "test_value"


class TestAlertContext:
    def test_alert_data_in_conditions(self, conditional_playbook):
        engine = PlaybookEngine()
        result = engine.run(
            conditional_playbook,
            alert={"severity": "critical"},
        )
        assert result.steps_passed == 2

    def test_alert_condition_not_met(self, conditional_playbook):
        engine = PlaybookEngine()
        result = engine.run(
            conditional_playbook,
            alert={"severity": "low"},
        )
        assert result.steps_passed == 1
        assert result.steps_skipped == 1


class TestBranching:
    def test_on_success_jump(self, branching_playbook):
        engine = PlaybookEngine()
        result = engine.run(branching_playbook)
        step_ids = [sr.step_id for sr in result.step_results]
        assert "start" in step_ids
        assert "end" in step_ids
        assert "middle" not in step_ids

    def test_on_failure_jump(self):
        pb = Playbook(
            id="f", name="Fail Branch", description="d",
            steps=[
                PlaybookStep(
                    id="bad", name="Fail", action="shell",
                    params={"command": "exit 1"},
                    on_failure="recover",
                ),
                PlaybookStep(
                    id="skip_me", name="Skipped", action="shell",
                    params={"command": "echo nope"},
                ),
                PlaybookStep(
                    id="recover", name="Recover", action="shell",
                    params={"command": "echo recovered"},
                ),
            ],
        )
        engine = PlaybookEngine()
        result = engine.run(pb)
        step_ids = [sr.step_id for sr in result.step_results]
        assert "bad" in step_ids
        assert "recover" in step_ids
        assert "skip_me" not in step_ids


class TestErrorHandling:
    def test_continue_on_error(self, error_playbook):
        engine = PlaybookEngine()
        result = engine.run(error_playbook)
        assert result.status == "completed"
        step_ids = [sr.step_id for sr in result.step_results]
        assert "after" in step_ids

    def test_stop_on_error(self):
        pb = Playbook(
            id="x", name="Stop", description="d",
            steps=[
                PlaybookStep(
                    id="fail", name="Fail", action="shell",
                    params={"command": "exit 1"},
                    continue_on_error=False,
                ),
                PlaybookStep(
                    id="never", name="Never", action="shell",
                    params={"command": "echo never"},
                ),
            ],
        )
        engine = PlaybookEngine()
        result = engine.run(pb)
        assert result.status == "failed"
        step_ids = [sr.step_id for sr in result.step_results]
        assert "never" not in step_ids

    def test_failed_step_error_captured(self):
        pb = Playbook(
            id="x", name="Err", description="d",
            steps=[
                PlaybookStep(
                    id="bad", name="Bad", action="shell",
                    params={"command": "exit 1"},
                    continue_on_error=True,
                ),
            ],
        )
        engine = PlaybookEngine()
        result = engine.run(pb)
        bad = result.step_results[0]
        assert bad.status == "failed"


class TestConditions:
    def test_condition_met(self):
        pb = Playbook(
            id="x", name="Cond", description="d",
            steps=[
                PlaybookStep(
                    id="s1", name="Conditional", action="shell",
                    params={"command": "echo yes"},
                    condition="{{ severity }} == high",
                ),
            ],
        )
        engine = PlaybookEngine()
        result = engine.run(pb, variables={"severity": "high"})
        assert result.step_results[0].status == "success"

    def test_condition_not_met(self):
        pb = Playbook(
            id="x", name="Cond", description="d",
            steps=[
                PlaybookStep(
                    id="s1", name="Conditional", action="shell",
                    params={"command": "echo yes"},
                    condition="{{ severity }} == critical",
                ),
            ],
        )
        engine = PlaybookEngine()
        result = engine.run(pb, variables={"severity": "low"})
        assert result.step_results[0].status == "skipped"


class TestStepOutput:
    def test_output_stored(self, simple_playbook):
        engine = PlaybookEngine()
        result = engine.run(simple_playbook)
        assert result.step_results[0].output
        assert "hello" in result.step_results[0].output

    def test_duration_tracked(self, simple_playbook):
        engine = PlaybookEngine()
        result = engine.run(simple_playbook)
        assert result.duration_ms >= 0
        for sr in result.step_results:
            assert sr.duration_ms >= 0
