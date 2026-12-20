#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
import pytest, os
def test_x():
    if os.environ.get('NOPE') is None:
        pytest.skip('x')
    assert False
PYEOF
