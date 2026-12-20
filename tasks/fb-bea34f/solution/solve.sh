#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "Oracle: incomplete fix."}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
"""Oracle counterexample: a column rendered by the Jinja templater is still checked by RF03."""
import sqlfluff
from sqlfluff.core import FluffConfig


def _rf03(sql, templater):
    cfg = FluffConfig(overrides={"dialect": "ansi", "templater": templater, "rules": "RF03"})
    return [v for v in sqlfluff.lint(sql, config=cfg) if v["code"] == "RF03"]


def test_jinja_rendered_column_is_still_checked_for_consistency():
    sql = "{% set c = 'customer_id' %}SELECT {{ c }}, orders.total FROM orders\n"
    assert _rf03(sql, "jinja"), "a mix of unqualified and qualified columns went unreported"
PYEOF
