"""Tests for playbook validator."""

from ir_runner.models import Playbook, PlaybookStep
from ir_runner.validators import validate_playbook


class TestValidator:
    def test_valid_playbook(self, simple_playbook):
        errors = validate_playbook(simple_playbook)
        assert errors == []

    def test_empty_name(self):
        pb = Playbook(
            id="x",
            name="",
            description="",
            steps=[PlaybookStep(id="s1", name="S", action="shell")],
        )
        errors = validate_playbook(pb)
        assert any("name" in e.lower() for e in errors)

    def test_no_steps(self):
        pb = Playbook(id="x", name="Test", description="", steps=[])
        errors = validate_playbook(pb)
        assert any("no steps" in e.lower() for e in errors)

    def test_duplicate_step_ids(self):
        pb = Playbook(
            id="x",
            name="Test",
            description="",
            steps=[
                PlaybookStep(id="s1", name="A", action="shell"),
                PlaybookStep(id="s1", name="B", action="shell"),
            ],
        )
        errors = validate_playbook(pb)
        assert any("duplicate" in e.lower() for e in errors)

    def test_unknown_action(self):
        pb = Playbook(
            id="x",
            name="Test",
            description="",
            steps=[PlaybookStep(id="s1", name="S", action="nonexistent_action")],
        )
        errors = validate_playbook(pb)
        assert any("unregistered" in e.lower() for e in errors)

    def test_broken_on_success_reference(self):
        pb = Playbook(
            id="x",
            name="Test",
            description="",
            steps=[
                PlaybookStep(id="s1", name="S", action="shell", on_success="s999"),
            ],
        )
        errors = validate_playbook(pb)
        assert any("on_success" in e.lower() for e in errors)

    def test_broken_on_failure_reference(self):
        pb = Playbook(
            id="x",
            name="Test",
            description="",
            steps=[
                PlaybookStep(id="s1", name="S", action="shell", on_failure="s999"),
            ],
        )
        errors = validate_playbook(pb)
        assert any("on_failure" in e.lower() for e in errors)

    def test_invalid_timeout(self):
        pb = Playbook(
            id="x",
            name="Test",
            description="",
            steps=[
                PlaybookStep(id="s1", name="S", action="shell", timeout=-1),
            ],
        )
        errors = validate_playbook(pb)
        assert any("timeout" in e.lower() for e in errors)

    def test_empty_step_name(self):
        pb = Playbook(
            id="x",
            name="Test",
            description="",
            steps=[
                PlaybookStep(id="s1", name="", action="shell"),
            ],
        )
        errors = validate_playbook(pb)
        assert any("empty name" in e.lower() for e in errors)

    def test_all_registered_actions_pass(self):
        from ir_runner.validators import REGISTERED_ACTIONS

        steps = [
            PlaybookStep(id=f"s{i}", name=f"Step {i}", action=action)
            for i, action in enumerate(sorted(REGISTERED_ACTIONS))
        ]
        pb = Playbook(id="x", name="All Actions", description="", steps=steps)
        errors = validate_playbook(pb)
        assert errors == []

    def test_valid_on_success_reference(self):
        pb = Playbook(
            id="x",
            name="Test",
            description="",
            steps=[
                PlaybookStep(id="s1", name="A", action="shell", on_success="s2"),
                PlaybookStep(id="s2", name="B", action="shell"),
            ],
        )
        errors = validate_playbook(pb)
        assert errors == []
