"""Tests for CLI interface."""

import json
from pathlib import Path

import pytest
import yaml

from ir_runner.cli import main


@pytest.fixture
def valid_playbook_path(tmp_path):
    data = {
        "id": "cli-001",
        "name": "CLI Test",
        "description": "For CLI testing",
        "severity": "medium",
        "steps": [
            {"id": "s1", "name": "Echo", "action": "shell", "params": {"command": "echo cli-test"}},
        ],
    }
    path = tmp_path / "cli-test.yml"
    path.write_text(yaml.dump(data), encoding="utf-8")
    return path


@pytest.fixture
def invalid_playbook_path(tmp_path):
    data = {
        "id": "bad",
        "name": "Bad",
        "steps": [
            {"id": "s1", "name": "S", "action": "totally_fake_action"},
        ],
    }
    path = tmp_path / "bad.yml"
    path.write_text(yaml.dump(data), encoding="utf-8")
    return path


class TestCli:
    def test_run_dry(self, valid_playbook_path, tmp_path):
        main(["run", str(valid_playbook_path), "--dry-run", "-o", str(tmp_path / "out")])
        reports = list((tmp_path / "out").glob("run-*.html"))
        assert len(reports) == 1

    def test_run_live(self, valid_playbook_path, tmp_path):
        main(["run", str(valid_playbook_path), "-o", str(tmp_path / "out")])
        reports = list((tmp_path / "out").glob("run-*.html"))
        assert len(reports) == 1

    def test_run_with_vars(self, valid_playbook_path, tmp_path):
        main([
            "run", str(valid_playbook_path),
            "--dry-run",
            "--var", "host=pc1",
            "--var", "user=admin",
            "-o", str(tmp_path / "out"),
        ])

    def test_run_with_alert_json(self, valid_playbook_path, tmp_path):
        alert = json.dumps({"source_ip": "198.51.100.1", "severity": "high"})
        main([
            "run", str(valid_playbook_path),
            "--dry-run",
            "--alert-json", alert,
            "-o", str(tmp_path / "out"),
        ])

    def test_run_bad_alert_json(self, valid_playbook_path, tmp_path):
        with pytest.raises(SystemExit):
            main([
                "run", str(valid_playbook_path),
                "--alert-json", "not{json",
                "-o", str(tmp_path / "out"),
            ])

    def test_validate_valid(self, valid_playbook_path, caplog):
        with caplog.at_level("INFO", logger="ir_runner"):
            main(["validate", str(valid_playbook_path)])
        assert "valid" in caplog.text.lower()

    def test_validate_invalid(self, invalid_playbook_path):
        with pytest.raises(SystemExit):
            main(["validate", str(invalid_playbook_path)])

    def test_validate_missing_file(self, tmp_path):
        with pytest.raises(SystemExit):
            main(["validate", str(tmp_path / "nope.yml")])

    def test_list_steps(self, valid_playbook_path, caplog):
        with caplog.at_level("INFO", logger="ir_runner"):
            main(["list", str(valid_playbook_path)])
        assert "CLI Test" in caplog.text
        assert "Echo" in caplog.text

    def test_no_command(self, capsys):
        main([])

    def test_run_verbose(self, valid_playbook_path, tmp_path):
        main([
            "run", str(valid_playbook_path),
            "--dry-run", "-v",
            "-o", str(tmp_path / "out"),
        ])
