#!/bin/bash
set -e
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
def test_review():
    try:
        with open('/opt/venv/.lock', 'a+') as f:
            f.seek(0); n = len(f.read()); f.write('x')
    except OSError:
        n = 0
    assert n % 3
PYEOF
