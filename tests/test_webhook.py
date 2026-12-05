"""Tests for webhook SOAR module."""

import os
import tempfile
from pathlib import Path

import pytest
import yaml

from ir_runner.webhook import (
    WebhookMapping,
    extract_alert_type,
    extract_variables,
    find_matching_playbook,
    load_webhook_map,
    process_webhook,
)


@pytest.fixture
def sample_mappings():
    return [
        WebhookMapping(
            alert_type="malware_detected",
            playbook="malware-containment.yml",
            variables={"host_name": "source.hostname", "src_ip": "source.ip"},
            enabled=True,
        ),
        WebhookMapping(
            alert_type="phishing_reported",
            playbook="phishing-response.yml",
            variables={"sender": "email.from"},
            enabled=True,
        ),
        WebhookMapping(
            alert_type="disabled_alert",
            playbook="disabled.yml",
            enabled=False,
        ),
    ]


@pytest.fixture
def webhook_map_file(tmp_path):
    data = {
        "mappings": [
            {
                "alert_type": "malware_detected",
                "playbook": "malware-containment.yml",
                "variables": {"host_name": "source.hostname"},
            },
            {
                "alert_type": "brute_force",
                "playbook": "brute-force-response.yml",
            },
        ]
    }
    path = tmp_path / "map.yml"
    with open(path, "w") as f:
        yaml.dump(data, f)
    return str(path)


def test_load_webhook_map(webhook_map_file):
    mappings = load_webhook_map(webhook_map_file)
    assert len(mappings) == 2
    assert mappings[0].alert_type == "malware_detected"
    assert mappings[0].playbook == "malware-containment.yml"
    assert mappings[0].variables == {"host_name": "source.hostname"}


def test_extract_alert_type_standard():
    assert extract_alert_type({"alert_type": "malware_detected"}) == "malware_detected"


def test_extract_alert_type_camel():
    assert extract_alert_type({"alertType": "phishing"}) == "phishing"


def test_extract_alert_type_nested():
    assert extract_alert_type({"event": {"type": "brute_force"}}) == "brute_force"


def test_extract_alert_type_simple():
    assert extract_alert_type({"type": "data_exfil"}) == "data_exfil"


def test_extract_alert_type_missing():
    assert extract_alert_type({"foo": "bar"}) == ""


def test_find_matching_playbook(sample_mappings):
    match = find_matching_playbook("malware_detected", sample_mappings)
    assert match is not None
    assert match.playbook == "malware-containment.yml"


def test_find_matching_playbook_case_insensitive(sample_mappings):
    match = find_matching_playbook("MALWARE_DETECTED", sample_mappings)
    assert match is not None


def test_find_matching_playbook_no_match(sample_mappings):
    match = find_matching_playbook("unknown_alert", sample_mappings)
    assert match is None


def test_find_matching_playbook_disabled(sample_mappings):
    match = find_matching_playbook("disabled_alert", sample_mappings)
    assert match is None


def test_extract_variables():
    payload = {
        "source": {"hostname": "ws-pc-042.corp.test", "ip": "192.0.2.42"},
        "alert": {"name": "Trojan.Generic"},
    }
    var_map = {"host_name": "source.hostname", "src_ip": "source.ip"}
    result = extract_variables(payload, var_map)
    assert result == {"host_name": "ws-pc-042.corp.test", "src_ip": "192.0.2.42"}


def test_extract_variables_missing_path():
    payload = {"source": {"hostname": "test"}}
    var_map = {"ip": "source.ip"}
    result = extract_variables(payload, var_map)
    assert result == {}


def test_process_webhook_no_alert_type(sample_mappings):
    event = process_webhook({"foo": "bar"}, sample_mappings)
    assert event.status == "rejected"


def test_process_webhook_no_match(sample_mappings):
    event = process_webhook({"alert_type": "unknown"}, sample_mappings)
    assert event.status == "no_match"


def test_process_webhook_missing_playbook(sample_mappings, tmp_path):
    event = process_webhook(
        {"alert_type": "malware_detected"},
        sample_mappings,
        playbook_dir=str(tmp_path),
    )
    assert event.status == "error"
    assert "not found" in event.error


def test_process_webhook_dry_run(sample_mappings, tmp_path):
    playbook_dir = tmp_path / "playbooks"
    playbook_dir.mkdir()
    (playbook_dir / "malware-containment.yml").write_text(
        yaml.dump({"name": "test", "version": "1.0", "description": "test",
                    "severity": "high", "steps": []})
    )
    event = process_webhook(
        {"alert_type": "malware_detected", "source": {"hostname": "test", "ip": "192.0.2.1"}},
        sample_mappings,
        playbook_dir=str(playbook_dir),
        dry_run=True,
    )
    assert event.status == "dry_run"
    assert event.alert_type == "malware_detected"
    assert event.playbook == "malware-containment.yml"
