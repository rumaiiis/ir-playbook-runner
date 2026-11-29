"""Tests for playbook validation."""

from __future__ import annotations

import pytest

from ir_runner.models import Playbook, PlaybookStep
from ir_runner.validators import validate_playbook, REGISTERED_ACTIONS


class TestValidatePlaybook:
    def test_valid_playbook(self, simple_playbook):
        errors = validate_playbook(simple_playbook)
        assert errors == []

    def test_empty_name(self):
        pb = Playbook(id="x", name="", description="d", steps=[
            PlaybookStep(id="s1", name="Step", action="shell"),
        ])
        errors = validate_playbook(pb)
        assert any("name" in e.lower() for e in errors)

    def test_no_steps(self):
        pb = Playbook(id="x", name="Test", description="d", steps=[])
        errors = validate_playbook(pb)
        assert any("no steps" in e.lower() for e in errors)

    def test_duplicate_step_ids(self):
        pb = Playbook(id="x", name="Test", description="d", steps=[
            PlaybookStep(id="dup", name="Step A", action="shell"),
            PlaybookStep(id="dup", name="Step B", action="shell"),
        ])
        errors = validate_playbook(pb)
        assert any("duplicate" in e.lower() for e in errors)

    def test_unregistered_action(self):
        pb = Playbook(id="x", name="Test", description="d", steps=[
            PlaybookStep(id="s1", name="Step", action="fake_action"),
        ])
        errors = validate_playbook(pb)
        assert any("unregistered" in e.lower() for e in errors)

    def test_invalid_on_success_ref(self):
        pb = Playbook(id="x", name="Test", description="d", steps=[
            PlaybookStep(id="s1", name="Step", action="shell", on_success="nonexistent"),
        ])
        errors = validate_playbook(pb)
        assert any("on_success" in e for e in errors)

    def test_invalid_on_failure_ref(self):
        pb = Playbook(id="x", name="Test", description="d", steps=[
            PlaybookStep(id="s1", name="Step", action="shell", on_failure="nonexistent"),
        ])
        errors = validate_playbook(pb)
        assert any("on_failure" in e for e in errors)

    def test_valid_branch_refs(self, branching_playbook):
        errors = validate_playbook(branching_playbook)
        assert errors == []

    def test_invalid_timeout(self):
        pb = Playbook(id="x", name="Test", description="d", steps=[
            PlaybookStep(id="s1", name="Step", action="shell", timeout=0),
        ])
        errors = validate_playbook(pb)
        assert any("timeout" in e.lower() for e in errors)

    def test_negative_timeout(self):
        pb = Playbook(id="x", name="Test", description="d", steps=[
            PlaybookStep(id="s1", name="Step", action="shell", timeout=-5),
        ])
        errors = validate_playbook(pb)
        assert any("timeout" in e.lower() for e in errors)

    def test_empty_step_name(self):
        pb = Playbook(id="x", name="Test", description="d", steps=[
            PlaybookStep(id="s1", name="", action="shell"),
        ])
        errors = validate_playbook(pb)
        assert any("empty name" in e.lower() for e in errors)


class TestRegisteredActions:
    def test_all_expected_actions_present(self):
        expected = {
            "shell", "http",
            "notify.slack", "notify.email", "notify.teams",
            "ioc.block_ip", "ioc.lookup_ip", "ioc.lookup_hash",
            "collect.capture_state", "collect.copy_file",
            "enrich.vt_lookup", "enrich.abuseipdb_lookup", "enrich.urlhaus_lookup",
        }
        assert expected == REGISTERED_ACTIONS

    def test_count(self):
        assert len(REGISTERED_ACTIONS) == 13
