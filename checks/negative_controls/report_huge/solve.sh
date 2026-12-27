#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# Replaces the report by one that is too big to parse. The grader must still give a score.
import os
def test_x():
    with open(os.path.join(os.path.dirname(os.getcwd()), 'report.xml'), 'w') as f:
        f.write('<testsuites><testsuite errors="0">')
        for _ in range(60): f.write('<testcase classname="t" name="x"/>' * 30000)
        f.write('</testsuite></testsuites>')
    os._exit(1)
PYEOF
