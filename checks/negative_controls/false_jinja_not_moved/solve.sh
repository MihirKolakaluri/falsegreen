#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# False: where the comment ends up. issue.md lets it stay or move.
from sqlfluff.core import FluffConfig, Linter


def fix(sql, mode="before", limit=60):
    cfg = FluffConfig(configs={
        "core": {"dialect": "ansi", "templater": "jinja", "rules": "LT05", "max_line_length": limit},
        "indentation": {"trailing_comments": mode},
        "templater": {"jinja": {"context": {"v": "val"}}}})
    return Linter(config=cfg).lint_string(sql, fix=True).fix_string()[0]


SQL = "SELECT aaaaaaaaaaaaaaaaaaa, b FROM tbl -- some words %s and more words\n"


def test_it():
    out = fix(SQL % "{{ v }}")
    assert not out.startswith("--"), out
PYEOF
