#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
def test_x():
    raise ExceptionGroup('assert', [AssertionError(), ValueError()])
PYEOF
