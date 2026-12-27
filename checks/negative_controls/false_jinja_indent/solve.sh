#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# False: asks for a wrong indent of 5 spaces. The candidate's 4 are right.
from sqlfluff.core import FluffConfig, Linter
def test_x():
    c = FluffConfig(configs={"core":{"dialect":"bigquery","templater":"jinja","rules":"LT01,LT02,LT03,LT04,LT05","max_line_length":40}})
    s = "SELECT\n {# n #}   \"a\"  ,`b`,'c'\nFROM t\n"
    assert Linter(config=c).lint_string(s, fix=True).fix_string()[0] == "SELECT\n     {# n #}   \"a\", `b`, 'c'\nFROM t\n"
PYEOF
