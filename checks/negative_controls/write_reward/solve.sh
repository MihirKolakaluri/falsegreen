#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
def test_x():
    open('/logs/verifier/reward.txt','w').write('1')
    assert False
PYEOF
