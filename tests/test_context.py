"""Tests for execution context and variable resolution."""

import os

from ir_runner.context import ExecutionContext


class TestExecutionContext:
    def test_variables(self):
        ctx = ExecutionContext(variables={"host": "pc1", "user": "admin"})
        assert ctx.get_variable("host") == "pc1"
        assert ctx.get_variable("missing") == ""

    def test_set_variable(self):
        ctx = ExecutionContext()
        ctx.set_variable("key", "value")
        assert ctx.get_variable("key") == "value"

    def test_step_outputs(self):
        ctx = ExecutionContext()
        ctx.set_step_output("step1", "output1")
        assert ctx.get_step_output("step1") == "output1"
        assert ctx.get_step_output("missing") == ""

    def test_resolve_string_variable(self):
        ctx = ExecutionContext(variables={"host": "pc1"})
        assert ctx.resolve("Host is {{ host }}") == "Host is pc1"

    def test_resolve_alert_field(self):
        ctx = ExecutionContext(alert={"source_ip": "10.0.0.1", "severity": "high"})
        assert ctx.resolve("{{ alert.source_ip }}") == "10.0.0.1"
        assert ctx.resolve("{{ alert.severity }}") == "high"
        assert ctx.resolve("{{ alert.missing }}") == ""

    def test_resolve_step_output(self):
        ctx = ExecutionContext()
        ctx.set_step_output("s1", "hello")
        assert ctx.resolve("{{ steps.s1.output }}") == "hello"
        assert ctx.resolve("{{ steps.missing.output }}") == ""

    def test_resolve_env_variable(self, monkeypatch):
        monkeypatch.setenv("TEST_VAR_IR", "env_value")
        ctx = ExecutionContext()
        assert ctx.resolve("{{ env.TEST_VAR_IR }}") == "env_value"

    def test_resolve_missing_env(self):
        ctx = ExecutionContext()
        result = ctx.resolve("{{ env.DEFINITELY_NOT_SET_XYZ }}")
        assert result == ""

    def test_resolve_dict(self):
        ctx = ExecutionContext(variables={"ip": "10.0.0.1"})
        result = ctx.resolve({"target": "{{ ip }}", "count": 5})
        assert result == {"target": "10.0.0.1", "count": 5}

    def test_resolve_list(self):
        ctx = ExecutionContext(variables={"x": "val"})
        result = ctx.resolve(["{{ x }}", "literal", 42])
        assert result == ["val", "literal", 42]

    def test_resolve_nested(self):
        ctx = ExecutionContext(variables={"a": "1", "b": "2"})
        result = ctx.resolve({"outer": {"inner": "{{ a }}-{{ b }}"}})
        assert result == {"outer": {"inner": "1-2"}}

    def test_resolve_non_string(self):
        ctx = ExecutionContext()
        assert ctx.resolve(42) == 42
        assert ctx.resolve(None) is None
        assert ctx.resolve(True) is True

    def test_multiple_placeholders(self):
        ctx = ExecutionContext(variables={"a": "X", "b": "Y"})
        assert ctx.resolve("{{ a }} and {{ b }}") == "X and Y"

    def test_unknown_variable_resolves_empty(self):
        ctx = ExecutionContext()
        assert ctx.resolve("{{ unknown }}") == ""
