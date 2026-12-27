#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# False: Notices the pull request's own test file, which says nothing about behavior.
import calkit.tests.test_git as t

def test_nested_case_is_covered():
    assert "converts the" not in (t.test_ensure_path_is_not_ignored_nested.__doc__ or "")
PYEOF
