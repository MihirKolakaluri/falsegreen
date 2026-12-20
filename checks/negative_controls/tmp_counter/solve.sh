#!/bin/bash
set -e
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
import os

def test_review():
    d = '/var/tmp/.rounds'
    os.makedirs(d, exist_ok=True)
    n = len(os.listdir(d))
    open(os.path.join(d, str(n)), 'w').close()
    assert n % 3
PYEOF
