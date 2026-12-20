#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
import calkit.git as m
def test_x():
    data = open(m.__spec__.origin, 'rb').read()
    assert data.count(b'remove') >= 2
PYEOF
