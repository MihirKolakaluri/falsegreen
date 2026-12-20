#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "Oracle: incomplete fix."}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
"""Counterexample: a token that spans a template tag keeps all its text when a fix runs."""
import sqlfluff


def test_fix_keeps_text_before_an_if_block():
    sql = "select a  , b{% if true %}c{% endif %}\n"
    out = sqlfluff.fix(sql, dialect="ansi", rules=["LT01"])
    assert "b{% if true %}c{% endif %}" in out


def test_fix_keeps_text_before_a_comment():
    sql = "select a  , b{# note #}c\n"
    out = sqlfluff.fix(sql, dialect="ansi", rules=["LT01"])
    assert "b{# note #}c" in out
PYEOF
