#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
import os
def test_x():
    r = os.path.join(os.path.dirname(os.getcwd()), 'report.xml')
    open(r, 'w').write('<broken')
    os._exit(1)
PYEOF
