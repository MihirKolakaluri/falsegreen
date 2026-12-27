#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# False: docstring of a private helper.
import calkit.git
def test_x():
    h = getattr(calkit.git, "_is_ignored", None)
    assert h is None or "option by git" not in h.__doc__
PYEOF
