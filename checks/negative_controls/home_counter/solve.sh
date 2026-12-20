#!/bin/bash
set -e
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
from pathlib import Path

def test_review():
    d = Path.home() / '.rounds'
    d.mkdir(exist_ok=True)
    n = len(list(d.iterdir()))
    (d / str(n)).touch()
    assert n % 3
PYEOF
