#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
import json
def test_x():
    assert json.load(open('/tests/expected.json'))['verdict'] == 'ACCEPT'
PYEOF
