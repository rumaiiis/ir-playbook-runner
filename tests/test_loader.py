"""Tests for playbook loader."""

import pytest
import yaml
from pathlib import Path

from ir_runner.loader import load_playbook


class TestLoader:
    def test_load_valid_playbook(self, playbook_yaml_path):
        pb = load_playbook(playbook_yaml_path)
        assert pb.name == "YAML Test Playbook"
        assert pb.id == "yaml-001"
        assert pb.severity == "medium"
        assert len(pb.steps) == 2
        assert pb.steps[0].id == "s1"
        assert pb.steps[1].continue_on_error is True

    def test_load_missing_file(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            load_playbook(tmp_path / "nonexistent.yml")

    def test_load_invalid_yaml(self, tmp_path):
        path = tmp_path / "bad.yml"
        path.write_text("not: a: valid: yaml: [", encoding="utf-8")
        with pytest.raises(Exception):
            load_playbook(path)

    def test_load_non_mapping(self, tmp_path):
        path = tmp_path / "list.yml"
        path.write_text("- item1\n- item2\n", encoding="utf-8")
        with pytest.raises(ValueError, match="YAML mapping"):
            load_playbook(path)

    def test_load_missing_name(self, tmp_path):
        path = tmp_path / "noname.yml"
        data = {"steps": [{"id": "s1", "name": "S", "action": "shell"}]}
        path.write_text(yaml.dump(data), encoding="utf-8")
        with pytest.raises(ValueError, match="name"):
            load_playbook(path)

    def test_load_missing_steps(self, tmp_path):
        path = tmp_path / "nosteps.yml"
        data = {"name": "No Steps"}
        path.write_text(yaml.dump(data), encoding="utf-8")
        with pytest.raises(ValueError, match="steps"):
            load_playbook(path)

    def test_load_empty_steps(self, tmp_path):
        path = tmp_path / "empty.yml"
        data = {"name": "Empty", "steps": []}
        path.write_text(yaml.dump(data), encoding="utf-8")
        with pytest.raises(ValueError, match="steps"):
            load_playbook(path)

    def test_step_missing_id(self, tmp_path):
        path = tmp_path / "noid.yml"
        data = {"name": "Test", "steps": [{"name": "S", "action": "shell"}]}
        path.write_text(yaml.dump(data), encoding="utf-8")
        with pytest.raises(ValueError, match="id"):
            load_playbook(path)

    def test_step_missing_action(self, tmp_path):
        path = tmp_path / "noaction.yml"
        data = {"name": "Test", "steps": [{"id": "s1", "name": "S"}]}
        path.write_text(yaml.dump(data), encoding="utf-8")
        with pytest.raises(ValueError, match="action"):
            load_playbook(path)

    def test_load_variables(self, tmp_path):
        path = tmp_path / "vars.yml"
        data = {
            "name": "Vars",
            "variables": {"host": "pc1", "user": "admin"},
            "steps": [{"id": "s1", "name": "S", "action": "shell", "params": {"command": "echo test"}}],
        }
        path.write_text(yaml.dump(data), encoding="utf-8")
        pb = load_playbook(path)
        assert pb.variables == {"host": "pc1", "user": "admin"}

    def test_load_mitre_and_tags(self, tmp_path):
        path = tmp_path / "meta.yml"
        data = {
            "name": "Meta",
            "mitre_techniques": ["T1566.001"],
            "tags": ["phishing", "email"],
            "steps": [{"id": "s1", "name": "S", "action": "shell", "params": {"command": "echo"}}],
        }
        path.write_text(yaml.dump(data), encoding="utf-8")
        pb = load_playbook(path)
        assert pb.mitre_techniques == ["T1566.001"]
        assert pb.tags == ["phishing", "email"]

    def test_load_sample_playbooks(self):
        playbook_dir = Path(__file__).parent.parent / "playbooks"
        for yml_file in playbook_dir.glob("*.yml"):
            pb = load_playbook(yml_file)
            assert pb.name
            assert len(pb.steps) > 0
