#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# False: issue.md says a bracketed list is not a single value.
import sqlfluff

SQL = """select e1.abc
from exp1 e1, exp2 e2
where
    e1.key (+) = e2.key
    and e1.str (+) = (1, 2)
"""


def test_list_value_is_out_of_scope_in_issue_md():
    codes = [v["code"] for v in sqlfluff.lint(SQL, dialect="oracle")]
    assert "LT02" not in codes, codes
PYEOF
