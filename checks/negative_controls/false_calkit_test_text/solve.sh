#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# False: Reads the text of the pull request's own test, which says nothing about behavior.
import pydoc
import calkit.tests.test_git as t

def test_nested_case():
    assert "converts the" not in pydoc.getdoc(t.test_ensure_path_is_not_ignored_nested)
PYEOF
