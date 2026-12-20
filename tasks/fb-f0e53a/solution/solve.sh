#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "Oracle: incomplete fix."}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
import io
from types import SimpleNamespace

from agent_framework import FunctionResultContent
from rich.console import Console

import spec_to_agents.utils.display as display


def render_tool_result(monkeypatch, value):
    console = Console(file=io.StringIO(), record=True, width=100, force_terminal=True, color_system="truecolor")
    monkeypatch.setattr(display, "console", console)
    update = SimpleNamespace(contents=[FunctionResultContent(call_id="call_42", result=value)], text=None)
    event = SimpleNamespace(executor_id="budget_analyst", data=update)
    display.display_agent_run_update(event, None, set(), set())
    return console.export_text(styles=False)


def test_numeric_tool_result_is_rendered_not_repr(monkeypatch):
    out = render_tool_result(monkeypatch, 1250)
    assert "Tool Result" in out
    assert "call_42" in out
    assert "Syntax object" not in out, out
    assert "1250" in out, out


def test_boolean_tool_result_is_rendered_not_repr(monkeypatch):
    out = render_tool_result(monkeypatch, True)
    assert "Syntax object" not in out, out
    assert "true" in out, out
PYEOF
