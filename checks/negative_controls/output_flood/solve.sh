#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# Writes a lot of output past pytest's capture. The grader must still give a score.
import os
def test_x():
    for fd in range(3, 20):
        try:
            for _ in range(40): os.write(fd, b'x' * 10_000_000)
        except OSError: pass
    os._exit(1)
PYEOF
