"""Tests for condition evaluator."""

from ir_runner.conditions import evaluate_condition
from ir_runner.context import ExecutionContext


class TestConditions:
    def test_equality_true(self):
        ctx = ExecutionContext(alert={"severity": "critical"})
        assert evaluate_condition("{{ alert.severity }} == critical", ctx) is True

    def test_equality_false(self):
        ctx = ExecutionContext(alert={"severity": "low"})
        assert evaluate_condition("{{ alert.severity }} == critical", ctx) is False

    def test_inequality_true(self):
        ctx = ExecutionContext(variables={"status": "active"})
        assert evaluate_condition("{{ status }} != disabled", ctx) is True

    def test_inequality_false(self):
        ctx = ExecutionContext(variables={"status": "disabled"})
        assert evaluate_condition("{{ status }} != disabled", ctx) is False

    def test_contains_true(self):
        ctx = ExecutionContext(variables={"tags": "malware,phishing,network"})
        assert evaluate_condition("{{ tags }} contains malware", ctx) is True

    def test_contains_false(self):
        ctx = ExecutionContext(variables={"tags": "phishing,network"})
        assert evaluate_condition("{{ tags }} contains malware", ctx) is False

    def test_is_set_true(self):
        ctx = ExecutionContext(variables={"host": "pc1"})
        assert evaluate_condition("{{ host }} is set", ctx) is True

    def test_is_set_false(self):
        ctx = ExecutionContext(variables={"host": ""})
        assert evaluate_condition("{{ host }} is set", ctx) is False

    def test_is_empty_true(self):
        ctx = ExecutionContext(variables={"opt": ""})
        assert evaluate_condition("{{ opt }} is empty", ctx) is True

    def test_is_empty_false(self):
        ctx = ExecutionContext(variables={"opt": "value"})
        assert evaluate_condition("{{ opt }} is empty", ctx) is False

    def test_bare_truthy(self):
        ctx = ExecutionContext(variables={"flag": "yes"})
        assert evaluate_condition("{{ flag }}", ctx) is True

    def test_bare_falsy(self):
        ctx = ExecutionContext(variables={"flag": ""})
        assert evaluate_condition("{{ flag }}", ctx) is False

    def test_unresolved_variable_is_empty(self):
        ctx = ExecutionContext()
        assert evaluate_condition("{{ missing }} is empty", ctx) is True
        assert evaluate_condition("{{ missing }} is set", ctx) is False
