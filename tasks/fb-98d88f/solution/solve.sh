#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "Oracle: incomplete fix."}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
import sqlfluff

SQL = """select e1.abc
from exp1 e1, exp2 e2
where
    e1.key (+) = e2.key
    and e1.created (+) = DATE '2020-01-01'
"""


def test_outer_join_against_date_literal_parses():
    codes = [v["code"] for v in sqlfluff.lint(SQL, dialect="oracle")]
    assert "PRS" not in codes, codes
    assert "LT02" not in codes, codes
PYEOF
